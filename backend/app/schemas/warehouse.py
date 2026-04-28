from pydantic import BaseModel
from app.schemas.product import ProductOut


class WarehouseCreate(BaseModel):
    name: str
    address: str
    lat: float
    lng: float


class WarehouseOut(BaseModel):
    id: int
    name: str
    address: str
    lat: float
    lng: float

    model_config = {"from_attributes": True}


class WarehouseProductOut(BaseModel):
    warehouse: WarehouseOut
    product: ProductOut
    quantity: int

    model_config = {"from_attributes": True}


class WarehouseStockUpdate(BaseModel):
    product_id: int
    quantity: int
