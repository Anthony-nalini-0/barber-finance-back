from fastapi import APIRouter, Depends
from app.schemas.barber_schema import BarberCreate, BarberUpdate
from app.services.barber_service import (
    create_barber,
    list_barbers,
    update_barber,
    deactivate_barber,
    get_barber,
    get_barbers_overview,
)
from app.dependencies.auth import get_current_user
from app.dependencies.role import require_role

router = APIRouter(prefix="/barbers", tags=["Barbers"])

@router.post("/", status_code=201)
def create(data: BarberCreate, user=Depends(require_role("owner"))):
    """Cadastra novo barbeiro (RF-030). Apenas owners."""
    return create_barber(data.model_dump(), owner_id=user["sub"])

@router.get("/overview")
def overview(user=Depends(get_current_user)):
    """
    Resumo da equipe para a tela Gestão de Barbeiros:
    total de barbeiros, média de comissão e mini-série histórica.
    """
    owner_id = _resolve_owner_id(user)
    return get_barbers_overview(owner_id)

@router.get("/")
def list_all(include_inactive: bool = False, user=Depends(get_current_user)):
    """
    Lista barbeiros (RF-033).
    Owner vê seus próprios barbeiros.
    Barber vê os colegas do mesmo owner.
    """
    owner_id = _resolve_owner_id(user)
    return list_barbers(owner_id, include_inactive)

@router.get("/{barber_id}")
def get_one(barber_id: str, user=Depends(get_current_user)):
    owner_id = _resolve_owner_id(user)
    return get_barber(barber_id, owner_id)

@router.put("/{barber_id}")
def update(barber_id: str, data: BarberUpdate, user=Depends(require_role("owner"))):
    """Atualiza dados de barbeiro (RF-031). Apenas owners."""
    return update_barber(barber_id, owner_id=user["sub"], data=data.model_dump())

@router.delete("/{barber_id}")
def deactivate(barber_id: str, user=Depends(require_role("owner"))):
    """Desativa barbeiro (RF-032). Apenas owners."""
    return deactivate_barber(barber_id, owner_id=user["sub"])

def _resolve_owner_id(user: dict) -> str:
    if user.get("role") == "owner":
        return user["sub"]
    from app.db.supabase_client import supabase_admin
    resp = supabase_admin.table("barbers").select("owner_id").eq("profile_id", user["sub"]).execute()
    if resp.data:
        return resp.data[0]["owner_id"]
    return user["sub"]