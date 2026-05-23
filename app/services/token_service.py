from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from app.core.config import settings
from app.db.supabase_client import supabase_admin

def create_access_token(data: dict) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {**data, "exp": expire, "type": "access"}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)

def create_refresh_token(user_id: str, email: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.refresh_token_expire_days
    )
    payload = {"sub": user_id, "exp": expire, "type": "refresh"}
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)

    supabase_admin.table("profiles").upsert(
        {"id": user_id, "email": email, "role": "owner"},
        on_conflict="id",
    ).execute()

    supabase_admin.table("refresh_tokens").insert({
        "user_id": user_id,
        "token": token,
        "expires_at": expire.isoformat(),
        "is_revoked": False,
    }).execute()

    return token

def verify_refresh_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
    except JWTError:
        return None

    if payload.get("type") != "refresh":
        return None

    result = (
        supabase_admin.table("refresh_tokens")
        .select("*")
        .eq("token", token)
        .eq("is_revoked", False)
        .execute()
    )
    return payload if result.data else None

def revoke_refresh_token(token: str) -> None:
    supabase_admin.table("refresh_tokens").update({"is_revoked": True}).eq(
        "token", token
    ).execute()

def rotate_refresh_token(old_token: str) -> str | None:
    payload = verify_refresh_token(old_token)
    if not payload:
        return None

    result = (
        supabase_admin.table("refresh_tokens")
        .select("user_id")
        .eq("token", old_token)
        .execute()
    )
    user_id = result.data[0]["user_id"] if result.data else None
    revoke_refresh_token(old_token)

    if not user_id:
        return None

    profile = supabase_admin.table("profiles").select("email").eq("id", user_id).execute()
    email = profile.data[0]["email"] if profile.data else ""

    return create_refresh_token(user_id, email)
