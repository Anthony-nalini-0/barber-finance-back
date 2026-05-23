from pydantic import BaseModel, model_validator
from typing import Optional, Literal
from uuid import UUID

EXPENSE_CATEGORIES = Literal[
    "produtos",
    "equipamentos",
    "aluguel",
    "marketing",
    "utilidades",
    "salarios",
    "manutencao",
    "outros",
]

class TransactionCreate(BaseModel):
    type: Literal["entrada", "saida"]
    amount: float
    payment_method: Literal["pix", "cartao", "dinheiro"]
    card_fee_rate: Optional[float] = None
    barber_id: Optional[UUID] = None
    service_name: Optional[str] = None
    notes: Optional[str] = None
    category: Optional[EXPENSE_CATEGORIES] = None
    supplier: Optional[str] = None
    receipt_number: Optional[str] = None
    
    @model_validator(mode="after")
    def validate_by_type(self) -> "TransactionCreate":
        if self.type == "entrada":
            if not self.service_name:
                raise ValueError("service_name é obrigatório para lançamentos de entrada.")
        if self.type == "saida":
            if not self.category:
                raise ValueError("category é obrigatório para lançamentos de saída.")
        return self

class TransactionUpdate(BaseModel):
    type: Optional[Literal["entrada", "saida"]] = None
    amount: Optional[float] = None
    payment_method: Optional[Literal["pix", "cartao", "dinheiro"]] = None
    card_fee_rate: Optional[float] = None
    barber_id: Optional[UUID] = None
    service_name: Optional[str] = None
    notes: Optional[str] = None
    category: Optional[EXPENSE_CATEGORIES] = None
    supplier: Optional[str] = None
    receipt_number: Optional[str] = None

    @model_validator(mode="after")
    def validate_by_type(self) -> "TransactionUpdate":
        if self.type == "entrada" and self.service_name is not None and not self.service_name:
            raise ValueError("service_name não pode ser vazio para entradas.")
        if self.type == "saida" and self.category is not None and not self.category:
            raise ValueError("category não pode ser vazia para saídas.")
        return self

class TransactionFilter(BaseModel):
    type: Optional[Literal["entrada", "saida"]] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    category: Optional[str] = None
