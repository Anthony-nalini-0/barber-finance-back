from app.db.supabase_client import supabase_admin
from datetime import datetime, timezone, timedelta

def _date_range(period: str | None, start_date: str | None, end_date: str | None) -> tuple[str, str]:
    """Resolve o intervalo de datas a partir dos filtros (RN-041)."""
    now = datetime.now(timezone.utc)

    if start_date and end_date:
        return start_date, end_date + "T23:59:59"

    if period == "week":
        start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0)
        return start.isoformat(), now.isoformat()

    if period == "day":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return start.isoformat(), now.isoformat()

    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return start.isoformat(), now.isoformat()

def get_report(owner_id: str, period: str | None, start_date: str | None, end_date: str | None) -> dict:
    """
    Relatório financeiro do período (RF-040 a RF-044):
    - faturamento total
    - ticket médio
    - total de comissões pagas
    - breakdown por método de pagamento
    - desempenho por barbeiro
    - dados para gráfico diário
    """
    start, end = _date_range(period, start_date, end_date)
    resp = (
        supabase_admin.table("transactions")
        .select("*, barbers(id, name, commission_rate)")
        .eq("owner_id", owner_id)
        .gte("created_at", start)
        .lte("created_at", end)
        .order("created_at")
        .execute()
    )
    transactions = resp.data or []
    entries = [t for t in transactions if t["type"] == "entrada"]
    exits = [t for t in transactions if t["type"] == "saida"]

    total_revenue = round(sum(t["net_amount"] for t in entries), 2)
    total_out = round(sum(t["net_amount"] for t in exits), 2)
    profit = round(total_revenue - total_out, 2)
    service_count = len(entries)
    avg_ticket = round(total_revenue / service_count, 2) if service_count > 0 else 0.0
    total_commissions = round(sum(t.get("commission", 0) or 0 for t in entries), 2)

    payment_breakdown: dict = {}
    for t in entries:
        method = t["payment_method"]
        payment_breakdown[method] = round(
            payment_breakdown.get(method, 0) + t["net_amount"], 2
        )

    barber_stats: dict = {}
    for t in entries:
        b = t.get("barbers")
        if not b:
            continue
        bid = b["id"]
        if bid not in barber_stats:
            barber_stats[bid] = {
                "barber_id": bid,
                "name": b["name"],
                "service_count": 0,
                "total_revenue": 0.0,
                "total_commission": 0.0,
            }
        barber_stats[bid]["service_count"] += 1
        barber_stats[bid]["total_revenue"] = round(
            barber_stats[bid]["total_revenue"] + t["net_amount"], 2
        )
        barber_stats[bid]["total_commission"] = round(
            barber_stats[bid]["total_commission"] + (t.get("commission") or 0), 2
        )

    avg_commission_rate = 0.0
    if barber_stats:
        rates = []
        for bid, stat in barber_stats.items():
            b_resp = (
                supabase_admin.table("barbers")
                .select("commission_rate")
                .eq("id", bid)
                .execute()
            )
            if b_resp.data:
                rates.append(b_resp.data[0]["commission_rate"])
        avg_commission_rate = round(sum(rates) / len(rates), 4) if rates else 0.0

    daily: dict = {}
    for t in entries:
        day = t["created_at"][:10]
        daily[day] = round(daily.get(day, 0) + t["net_amount"], 2)

    daily_out: dict = {}
    for t in exits:
        day = t["created_at"][:10]
        daily_out[day] = round(daily_out.get(day, 0) + t["net_amount"], 2)

    all_days = sorted(set(daily.keys()) | set(daily_out.keys()))
    daily_chart = [
        {"date": d, "revenue": daily.get(d, 0), "out": daily_out.get(d, 0)}
        for d in all_days
    ]

    return {
        "period": {"start": start, "end": end},
        "total_revenue": total_revenue,
        "total_out": total_out,
        "profit": profit,
        "service_count": service_count,
        "avg_ticket": avg_ticket,
        "total_commissions": total_commissions,
        "avg_commission_rate": avg_commission_rate,
        "payment_breakdown": payment_breakdown,
        "barber_performance": list(barber_stats.values()),
        "daily_chart": daily_chart,
        "transactions": transactions,
    }