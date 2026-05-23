from fastapi import HTTPException
from app.db.supabase_client import supabase_admin
from datetime import datetime, timezone


def _calc_commission(amount: float, barber_id: str | None, tx_type: str) -> float:
    """
    Calcula comissão do barbeiro (RN-010, RN-011).
    Comissão incide apenas sobre transações de entrada (serviços).
    """
    if tx_type != "entrada" or not barber_id:
        return 0.0

    resp = (
        supabase_admin.table("barbers")
        .select("commission_rate, active")
        .eq("id", str(barber_id))
        .execute()
    )
    if not resp.data:
        return 0.0

    barber = resp.data[0]
    if not barber.get("active", False):
        return 0.0

    return round(amount * barber["commission_rate"], 2)

def _calc_net_amount(amount: float, payment_method: str, card_fee_rate: float | None) -> float:
    """
    Aplica taxa de cartão se aplicável (RN-020, RN-021).
    Pix e dinheiro: sem taxa.
    """
    if payment_method == "cartao" and card_fee_rate and card_fee_rate > 0:
        return round(amount * (1 - card_fee_rate), 2)
    return amount

def create_transaction(data: dict, owner_id: str) -> dict:
    """Registra transação com cálculo automático de comissão e taxa."""
    barber_id = data.get("barber_id")
    if barber_id:
        barber_id = str(barber_id)

    amount = data["amount"]
    payment_method = data["payment_method"]
    card_fee_rate = data.get("card_fee_rate")
    tx_type = data["type"]

    net_amount = _calc_net_amount(amount, payment_method, card_fee_rate)
    commission = _calc_commission(amount, barber_id, tx_type)

    payload = {
        "owner_id": owner_id,
        "type": tx_type,
        "amount": amount,
        "net_amount": net_amount,
        "commission": commission,
        "payment_method": payment_method,
        "card_fee_rate": card_fee_rate,
        "barber_id": barber_id,
        "service_name": data.get("service_name"),
        "category": data.get("category"),
        "supplier": data.get("supplier"),
        "receipt_number": data.get("receipt_number"),
        "notes": data.get("notes"),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    response = supabase_admin.table("transactions").insert(payload).execute()
    if not response.data:
        raise HTTPException(500, "Erro ao registrar transação")
    return response.data[0]

def update_transaction(data: dict, transaction_id: str, owner_id: str) -> dict:
    """Atualiza uma transação que pertence ao owner."""
    check = (
        supabase_admin.table("transactions")
        .select("id")
        .eq("id", transaction_id)
        .eq("owner_id", owner_id)
        .execute()
    )
    if not check.data:
        raise HTTPException(404, "Transação não encontrada")

    existing = (
        supabase_admin.table("transactions")
        .select("amount, payment_method, card_fee_rate, barber_id, type")
        .eq("id", transaction_id)
        .execute()
    ).data[0]

    amount         = data.get("amount",         existing["amount"])
    payment_method = data.get("payment_method", existing["payment_method"])
    card_fee_rate  = data.get("card_fee_rate",  existing["card_fee_rate"])
    barber_id      = data.get("barber_id",      existing["barber_id"])
    tx_type        = data.get("type",           existing["type"])

    if barber_id:
        barber_id = str(barber_id)

    payload = {k: v for k, v in data.items() if v is not None}
    payload["net_amount"] = _calc_net_amount(amount, payment_method, card_fee_rate)
    payload["commission"] = _calc_commission(amount, barber_id, tx_type)

    response = (
        supabase_admin.table("transactions")
        .update(payload)
        .eq("id", transaction_id) 
        .execute()
    )
    if not response.data:
        raise HTTPException(500, "Erro ao atualizar transação")
    return response.data[0]
    
def delete_transaction(transaction_id: str, owner_id: str) -> dict:
    """Remove uma transação garantindo que pertence ao owner."""
    check = (
        supabase_admin.table("transactions")
        .select("id")
        .eq("id", transaction_id)
        .eq("owner_id", owner_id)
        .execute()
    )
    if not check.data:
        raise HTTPException(404, "Transação não encontrada")

    supabase_admin.table("transactions").delete().eq("id", transaction_id).execute()
    return {"message": "Transação removida"}

def list_transactions(
    owner_id: str,
    tx_type: str | None,
    start_date: str | None,
    end_date: str | None,
    category: str | None = None,
) -> list:
    """Lista transações com filtros opcionais."""
    query = (
        supabase_admin.table("transactions")
        .select("*, barbers(id, name)")
        .eq("owner_id", owner_id)
        .order("created_at", desc=True)
    )
    if tx_type:
        query = query.eq("type", tx_type)
    if category:
        query = query.eq("category", category)
    if start_date:
        query = query.gte("created_at", start_date)
    if end_date:
        query = query.lte("created_at", end_date + "T23:59:59")
    response = query.execute()
    return response.data