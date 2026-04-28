from sqlalchemy import String, Float, ForeignKey, Integer, Enum as PgEnum, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
import enum

from app.db.base import Base


class OrderStatus(str, enum.Enum):
    pending = "pending"        # создан, ждёт обработки
    processing = "processing"  # принят, назначен курьер
    in_transit = "in_transit"  # в пути
    delivered = "delivered"    # доставлен
    cancelled = "cancelled"    # отменён


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    courier_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    warehouse_id: Mapped[int | None] = mapped_column(ForeignKey("warehouses.id"), nullable=True)

    status: Mapped[OrderStatus] = mapped_column(PgEnum(OrderStatus), default=OrderStatus.pending)

    delivery_lat: Mapped[float] = mapped_column(Float)
    delivery_lng: Mapped[float] = mapped_column(Float)
    delivery_address: Mapped[str] = mapped_column(String(500))

    # порядковый номер в маршруте курьера (после оптимизации)
    route_sequence: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["User"] = relationship("User", back_populates="orders", foreign_keys=[user_id])
    courier: Mapped["User | None"] = relationship("User", foreign_keys=[courier_id])
    warehouse: Mapped["Warehouse | None"] = relationship("Warehouse", back_populates="orders")
    items: Mapped[list["OrderItem"]] = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int] = mapped_column(Integer)
    price_at_order: Mapped[float] = mapped_column(Float)

    order: Mapped["Order"] = relationship("Order", back_populates="items")
    product: Mapped["Product"] = relationship("Product", back_populates="order_items")
