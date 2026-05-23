from fastapi import Depends, HTTPException, status
from app.dependencies.auth import get_current_user

def require_role(*roles: str):
    """Verifica se o usuário possui um dos roles permitidos."""
    def checker(user=Depends(get_current_user)):
        if user.get("role") not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Sem permissão")
        return user
    return checker