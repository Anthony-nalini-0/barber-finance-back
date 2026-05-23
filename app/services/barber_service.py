from fastapi import HTTPException
from app.db.supabase_client import supabase_admin

def create_barber(data: dict, owner_id: str) -> dict:
    """Cria um barbeiro vinculado ao owner (RF-030)."""
    payload = {
        "name": data["name"],
        "phone": data.get("phone"),
        "commission_rate": data["commission_rate"],
        "active": True,
        "owner_id": owner_id,
    }
    response = supabase_admin.table("barbers").insert(payload).execute()
    if not response.data:
        raise HTTPException(500, "Erro ao criar barbeiro")
    return response.data[0]

def list_barbers(owner_id: str, include_inactive: bool = False) -> list:
    """Lista barbeiros do owner (RF-033). Por padrão, apenas ativos."""
    query = supabase_admin.table("barbers").select("*").eq("owner_id", owner_id)
    if not include_inactive:
        query = query.eq("active", True)
    response = query.order("name").execute()
    return response.data

def update_barber(barber_id: str, owner_id: str, data: dict) -> dict:
    """Atualiza dados de um barbeiro (RF-031)."""
    _get_barber_or_404(barber_id, owner_id)

    payload = {k: v for k, v in data.items() if v is not None}
    response = (
        supabase_admin.table("barbers")
        .update(payload)
        .eq("id", barber_id)
        .execute()
    )
    if not response.data:
        raise HTTPException(500, "Erro ao atualizar barbeiro")
    return response.data[0]

def deactivate_barber(barber_id: str, owner_id: str) -> dict:
    """Desativa um barbeiro (soft delete — RF-032)."""
    _get_barber_or_404(barber_id, owner_id)
    response = (
        supabase_admin.table("barbers")
        .update({"active": False})
        .eq("id", barber_id)
        .execute()
    )
    if not response.data:
        raise HTTPException(500, "Erro ao desativar barbeiro")
    return {"message": "Barbeiro desativado"}

def get_barber(barber_id: str, owner_id: str) -> dict:
    return _get_barber_or_404(barber_id, owner_id)

def get_barbers_overview(owner_id: str) -> dict:
    """
    Retorna resumo da equipe para a tela Gestão de Barbeiros (RF-033):
    - total de barbeiros ativos
    - média da taxa de comissão
    - mini-série dos últimos 6 meses de comissão total (para o gráfico sparkline)
    """
    from datetime import datetime, timezone, timedelta

    barbers = list_barbers(owner_id, include_inactive=False)
    total = len(barbers)
    avg_commission_rate = round(
        sum(b["commission_rate"] for b in barbers) / total * 100, 1
    ) if total > 0 else 0.0

    now = datetime.now(timezone.utc)
    commission_series = []
    for i in range(5, -1, -1):
        ref = now.replace(day=1) - timedelta(days=i * 28)
        m_start = ref.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if i == 0:
            m_end = now
        else:
            next_m = (m_start.replace(day=28) + timedelta(days=4)).replace(day=1)
            m_end = next_m - timedelta(seconds=1)

        resp = (
            supabase_admin.table("transactions")
            .select("commission")
            .eq("owner_id", owner_id)
            .eq("type", "entrada")
            .gte("created_at", m_start.isoformat())
            .lte("created_at", m_end.isoformat())
            .execute()
        )
        total_commission = round(sum((r.get("commission") or 0) for r in (resp.data or [])), 2)
        commission_series.append({"month": m_start.strftime("%Y-%m"), "total_commission": total_commission})

    return {
        "total_barbers": total,
        "avg_commission_rate_pct": avg_commission_rate,
        "commission_series": commission_series,
    }

def _get_barber_or_404(barber_id: str, owner_id: str) -> dict:
    response = (
        supabase_admin.table("barbers")
        .select("*")
        .eq("id", barber_id)
        .eq("owner_id", owner_id)
        .execute()
    )
    if not response.data:
        raise HTTPException(404, "Barbeiro não encontrado")
    return response.data[0]