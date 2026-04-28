from sqlalchemy import String, Enum as PgEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.db.base import Base


class UserRole(str, enum.Enum):
    admin = "admin"
    courier = "courier"
    user = "user"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(PgEnum(UserRole), default=UserRole.user)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)

    orders: Mapped[list["Order"]] = relationship("Order", back_populates="user", foreign_keys="[Order.user_id]")
    courier_routes: Mapped[list["CourierRoute"]] = relationship("CourierRoute", back_populates="courier")
