from app.db.supabase_client import supabase, supabase_admin
from app.services.token_service import create_access_token, create_refresh_token
from app.services.user_service import get_user_role


def register_user(email: str, password: str, fantasy_name: str, owner_name: str, phone: str):
    response = supabase.auth.sign_up({"email": email, "password": password})

    if response.user is None:
        return response

    user_id = str(response.user.id)
    supabase_admin.table("profiles").update({
        "fantasy_name": fantasy_name,
        "owner_name": owner_name,
        "phone": phone,
    }).eq("id", user_id).execute()

    return response

def login_user(email: str, password: str) -> dict | None:
    try:
        response = supabase.auth.sign_in_with_password(
            {"email": email, "password": password}
        )
    except Exception:
        return None

    if response.user is None:
        return None

    user_id = str(response.user.id)
    role = get_user_role(user_id)

    access_token = create_access_token({"sub": user_id, "email": email, "role": role})
    refresh_token = create_refresh_token(user_id, email)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }