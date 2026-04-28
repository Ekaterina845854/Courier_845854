from pydantic import BaseModel
from datetime import datetime
from app.models.order import OrderStatus


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int


class OrderCreate(BaseModel):
    delivery_lat: float
    delivery_lng: float
    delivery_address: str
    items: list[OrderItemCreate]


class OrderItemOut(BaseModel):
    product_id: int
    quantity: int
    price_at_order: float

    model_config = {"from_attributes": True}


class OrderOut(BaseModel):
    id: int
    user_id: int
    courier_id: int | None
    warehouse_id: int | None
    status: OrderStatus
    delivery_lat: float
    delivery_lng: float
    delivery_address: str
    route_sequence: int | None
    created_at: datetime
    items: list[OrderItemOut]

    model_config = {"from_attributes": True}


class OrderUpdate(BaseModel):
    status: OrderStatus | None = None
    courier_id: int | None = None
    warehouse_id: int | None = None
