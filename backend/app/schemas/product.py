from pydantic import BaseModel
from decimal import Decimal


class ProductCreate(BaseModel):
    name: str
    description: str | None = None
    price: Decimal
    category: str
    image_url: str | None = None
    weight_kg: float = 1.0


class ProductUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    price: Decimal | None = None
    category: str | None = None
    image_url: str | None = None
    weight_kg: float | None = None


class ProductOut(BaseModel):
    id: int
    name: str
    description: str | None
    price: Decimal
    category: str
    image_url: str | None
    weight_kg: float

    model_config = {"from_attributes": True}
