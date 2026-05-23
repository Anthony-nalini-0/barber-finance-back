from fastapi import APIRouter, Depends, Query
from typing import Optional
from app.services.report_service import get_report
from app.dependencies.auth import get_current_user

router = APIRouter(prefix="/reports", tags=["Reports"])

@router.get("/")
def report(
    period: Optional[str] = Query(None, description="month | week | day"),
    start_date: Optional[str] = Query(None, description="ISO date: 2026-04-01"),
    end_date: Optional[str] = Query(None, description="ISO date: 2026-04-30"),
    user=Depends(get_current_user),
):
    """Relatório financeiro do período (RF-040 a RF-044)."""
    owner_id = user["sub"] if user["role"] == "owner" else _get_owner_id(user["sub"])
    return get_report(owner_id, period, start_date, end_date)

def _get_owner_id(profile_id: str) -> str:
    from app.db.supabase_client import supabase_admin
    resp = supabase_admin.table("barbers").select("owner_id").eq("profile_id", profile_id).execute()
    return resp.data[0]["owner_id"] if resp.data else profile_id