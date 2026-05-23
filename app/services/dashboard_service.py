from app.db.supabase_client import supabase_admin
from datetime import datetime, timezone

def get_dashboard(owner_id: str) -> dict:
    """
    Retorna dados do dashboard financeiro (RF-010 a RF-014):
    - saldo atual (entradas - saídas do mês corrente)
    - total de entradas e saídas do mês
    - meta mensal configurada
    - progresso em relação à meta
    - ganhos do dia (entradas líquidas do dia corrente)
    - comissões a pagar (soma de comissões do mês)
    - atividades recentes (últimas 10 transações)
    """
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()

    resp = (
        supabase_admin.table("transactions")
        .select("type, net_amount, amount, commission, payment_method, created_at, service_name, notes, supplier, barbers(id, name)")
        .eq("owner_id", owner_id)
        .gte("created_at", month_start)
        .order("created_at", desc=True)
        .execute()
    )
    transactions = resp.data or []

    total_in = sum(t["net_amount"] for t in transactions if t["type"] == "entrada")
    total_out = sum(t["net_amount"] for t in transactions if t["type"] == "saida")
    balance = round(total_in - total_out, 2)

    daily_earnings = round(
        sum(t["net_amount"] for t in transactions if t["type"] == "entrada" and t["created_at"] >= day_start),
        2,
    )

    pending_commissions = round(
        sum((t.get("commission") or 0) for t in transactions if t["type"] == "entrada"),
        2,
    )

    goal_resp = (
        supabase_admin.table("profiles")
        .select("monthly_goal")
        .eq("id", owner_id)
        .execute()
    )
    monthly_goal = 0.0
    if goal_resp.data:
        monthly_goal = goal_resp.data[0].get("monthly_goal") or 0.0

    goal_progress = round(balance / monthly_goal * 100, 1) if monthly_goal > 0 else 0.0

    return {
        "balance": balance,
        "total_in": round(total_in, 2),
        "total_out": round(total_out, 2),
        "monthly_goal": monthly_goal,
        "goal_progress_pct": goal_progress,
        "daily_earnings": daily_earnings,
        "pending_commissions": pending_commissions,
        "recent_activities": transactions[:10],
    }

def set_monthly_goal(owner_id: str, goal: float) -> dict:
    """Configura meta mensal do owner (RF-012)."""
    supabase_admin.table("profiles").update({"monthly_goal": goal}).eq("id", owner_id).execute()
    return {"monthly_goal": goal}

def get_cashflow_summary(owner_id: str) -> dict:
    """
    Retorna resumo do dia para a tela Fluxo de Caixa:
    - saldo do dia (entradas líquidas - saídas do dia)
    - percentual da meta diária atingida (meta mensal / 26 dias úteis estimados)
    - lançamentos recentes do dia (últimos 10)
    """
    now = datetime.now(timezone.utc)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()

    resp = (
        supabase_admin.table("transactions")
        .select("type, net_amount, commission, payment_method, created_at, service_name, notes, category, supplier, receipt_number, barbers(id, name)")
        .eq("owner_id", owner_id)
        .gte("created_at", day_start)
        .order("created_at", desc=True)
        .execute()
    )
    today_txs = resp.data or []

    daily_in = round(sum(t["net_amount"] for t in today_txs if t["type"] == "entrada"), 2)
    daily_out = round(sum(t["net_amount"] for t in today_txs if t["type"] == "saida"), 2)
    daily_balance = round(daily_in - daily_out, 2)

    goal_resp = (
        supabase_admin.table("profiles")
        .select("monthly_goal, daily_goal")
        .eq("id", owner_id)
        .execute()
    )
    monthly_goal = 0.0
    daily_goal = 0.0
    if goal_resp.data:
        row = goal_resp.data[0]
        monthly_goal = row.get("monthly_goal") or 0.0
        daily_goal = row.get("daily_goal") or round(monthly_goal / 26, 2)

    daily_goal_pct = round(daily_balance / daily_goal * 100, 1) if daily_goal > 0 else 0.0

    return {
        "daily_balance": daily_balance,
        "daily_in": daily_in,
        "daily_out": daily_out,
        "daily_goal": daily_goal,
        "daily_goal_pct": daily_goal_pct,
        "recent_transactions": today_txs[:10],
    }