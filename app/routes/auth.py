from fastapi import APIRouter, HTTPException, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.schemas.auth_schema import RegisterSchema, LoginSchema, RefreshSchema
from app.services.auth_service import register_user, login_user
from app.services.token_service import (
    create_access_token,
    rotate_refresh_token,
    verify_refresh_token,
    revoke_refresh_token,
)

limiter = Limiter(key_func=get_remote_address)
router = APIRouter(prefix="/auth", tags=["Auth"])

@router.post("/register", status_code=201)
def register(data: RegisterSchema):
    response = register_user(data.email, data.password, data.fantasy_name, data.owner_name, data.phone)
    if response.user is None:
        raise HTTPException(400, "Erro ao registrar usuário")
    return {"message": "Usuário criado com sucesso"}

@router.post("/login")
@limiter.limit("5/minute")
def login(request: Request, data: LoginSchema):
    tokens = login_user(data.email, data.password)
    if tokens is None:
        raise HTTPException(401, "Credenciais inválidas")
    return tokens

@router.post("/refresh")
def refresh(data: RefreshSchema):
    payload = verify_refresh_token(data.refresh_token)
    if not payload:
        raise HTTPException(401, "Refresh token inválido ou expirado")

    from app.services.user_service import get_user_role
    from app.db.supabase_client import supabase_admin

    user_id = payload["sub"]
    role = get_user_role(user_id)
    profile = supabase_admin.table("profiles").select("email").eq("id", user_id).execute()
    email = profile.data[0]["email"] if profile.data else ""

    new_access = create_access_token({"sub": user_id, "email": email, "role": role})
    new_refresh = rotate_refresh_token(data.refresh_token)

    if new_refresh is None:
        raise HTTPException(401, "Não foi possível rotacionar o token")

    return {"access_token": new_access, "refresh_token": new_refresh, "token_type": "bearer"}

@router.post("/logout")
def logout(data: RefreshSchema):
    revoke_refresh_token(data.refresh_token)
    return {"message": "Logout realizado com sucesso"}