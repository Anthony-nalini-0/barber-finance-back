from app.db.supabase_client import supabase_admin

def get_user_role(user_id: str) -> str:
    """Retorna o role pelo user_id (UUID). Padrão: 'owner'."""
    response = (
        supabase_admin.table("profiles").select("role").eq("id", user_id).execute()
    )
    if response.data:
        return response.data[0].get("role", "owner")
    return "owner"