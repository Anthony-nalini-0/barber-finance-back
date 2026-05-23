from fastapi import APIRouter, Depends
from app.dependencies.auth import get_current_user
from app.dependencies.role import require_role
from app.db.supabase_client import supabase_admin

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/me")
def me(user=Depends(get_current_user)):
    """Retorna dados do usuário autenticado."""
    profile = supabase_admin.table("profiles").select("*").eq("id", user["sub"]).execute()
    return profile.data[0] if profile.data else user