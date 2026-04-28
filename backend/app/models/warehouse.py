from sqlalchemy import String, Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Warehouse(Base):
    __tablename__ = "warehouses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    address: Mapped[str] = mapped_column(String(500))
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)

    products: Mapped[list["WarehouseProduct"]] = relationship("WarehouseProduct", back_populates="warehouse")
    orders: Mapped[list["Order"]] = relationship("Order", back_populates="warehouse")


class WarehouseProduct(Base):
    __tablename__ = "warehouse_products"

    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouses.id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    quantity: Mapped[int] = mapped_column(Integer, default=0)

    warehouse: Mapped["Warehouse"] = relationship("Warehouse", back_populates="products")
    product: Mapped["Product"] = relationship("Product", back_populates="warehouse_products")
