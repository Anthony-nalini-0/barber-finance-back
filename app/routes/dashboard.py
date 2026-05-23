from fastapi import APIRouter, Depends
from app.services.dashboard_service import get_dashboard, set_monthly_goal, get_cashflow_summary
from app.schemas.dashboard_schema import MonthlyGoalUpdate
from app.dependencies.auth import get_current_user
from app.dependencies.role import require_role

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/")
def dashboard(user=Depends(get_current_user)):
    """Dashboard financeiro do mês atual (RF-010 a RF-014)."""
    owner_id = user["sub"] if user["role"] == "owner" else _get_owner_id(user["sub"])
    return get_dashboard(owner_id)

@router.get("/cashflow")
def cashflow_summary(user=Depends(get_current_user)):
    """Resumo do dia para a tela Fluxo de Caixa: saldo do dia e % da meta diária."""
    owner_id = user["sub"] if user["role"] == "owner" else _get_owner_id(user["sub"])
    return get_cashflow_summary(owner_id)

@router.put("/goal")
def update_goal(data: MonthlyGoalUpdate, user=Depends(require_role("owner"))):
    """Configura meta mensal (RF-012)."""
    return set_monthly_goal(user["sub"], data.goal)

def _get_owner_id(profile_id: str) -> str:
    from app.db.supabase_client import supabase_admin
    resp = supabase_admin.table("barbers").select("owner_id").eq("profile_id", profile_id).execute()
    return resp.data[0]["owner_id"] if resp.data else profile_id
