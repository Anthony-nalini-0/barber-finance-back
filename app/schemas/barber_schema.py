from pydantic import BaseModel
from typing import Optional
from uuid import UUID

class BarberCreate(BaseModel):
    name: str
    phone: Optional[str] = None
    commission_rate: float

class BarberUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    commission_rate: Optional[float] = None
    active: Optional[bool] = None

class BarberOut(BaseModel):
    id: str
    name: str
    phone: Optional[str]
    commission_rate: float
    active: bool
    created_at: str
