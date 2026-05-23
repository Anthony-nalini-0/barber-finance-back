from fastapi import APIRouter, Depends, Query
from typing import Optional
from app.schemas.transaction_schema import TransactionCreate, TransactionUpdate
from app.services.transaction_service import create_transaction, list_transactions, delete_transaction, update_transaction
from app.dependencies.auth import get_current_user

router = APIRouter(prefix="/transactions", tags=["Transactions"])

@router.post("/", status_code=201)
def create_new(data: TransactionCreate, user=Depends(get_current_user)):
    """Registra nova transação (RF-020, RF-021, RF-022, RF-023)."""
    owner_id = user["sub"] if user["role"] == "owner" else _get_owner_id(user["sub"])
    return create_transaction(data.model_dump(), owner_id=owner_id)

@router.get("/")
def list_all(
    type: Optional[str] = Query(None, description="entrada ou saida"),
    start_date: Optional[str] = Query(None, description="ISO date: 2026-04-01"),
    end_date: Optional[str] = Query(None, description="ISO date: 2026-04-30"),
    category: Optional[str] = Query(None, description="categoria da despesa (saídas)"),
    user=Depends(get_current_user),
):
    """Lista transações com filtros opcionais (RF-026)."""
    owner_id = user["sub"] if user["role"] == "owner" else _get_owner_id(user["sub"])
    return list_transactions(owner_id, type, start_date, end_date, category)

@router.put("/{transaction_id}", status_code=200) 
def update(transaction_id: str, data: TransactionUpdate, user=Depends(get_current_user)):
    """Edita uma transação (parcial ou completa)."""
    owner_id = user["sub"] if user["role"] == "owner" else _get_owner_id(user["sub"])
    return update_transaction(data.model_dump(exclude_none=True), transaction_id, owner_id)

@router.delete("/{transaction_id}", status_code=200)
def delete(transaction_id: str, user=Depends(get_current_user)):
    """Remove uma transação (apenas do próprio owner)."""
    owner_id = user["sub"] if user["role"] == "owner" else _get_owner_id(user["sub"])
    return delete_transaction(transaction_id, owner_id)

def _get_owner_id(profile_id: str) -> str:
    from app.db.supabase_client import supabase_admin
    resp = supabase_admin.table("barbers").select("owner_id").eq("profile_id", profile_id).execute()
    return resp.data[0]["owner_id"] if resp.data else profile_id