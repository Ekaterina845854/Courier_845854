from sqlalchemy import ForeignKey, Date, JSON, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import date

from app.db.base import Base


class CourierRoute(Base):
    """Оптимизированный маршрут курьера на день."""

    __tablename__ = "courier_routes"

    id: Mapped[int] = mapped_column(primary_key=True)
    courier_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    route_date: Mapped[date] = mapped_column(Date)

    # JSON: список order_id в порядке объезда после оптимизации
    ordered_stop_ids: Mapped[list] = mapped_column(JSON, default=list)

    # JSON: список координат маршрута [[lat, lng], ...]
    polyline: Mapped[list] = mapped_column(JSON, default=list)

    # метрики
    total_distance_km: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_duration_min: Mapped[float] = mapped_column(Float, default=0.0)

    # алгоритм, которым считали ('ortools' | 'genetic' | 'greedy')
    algorithm_used: Mapped[str] = mapped_column(default="ortools")

    courier: Mapped["User"] = relationship("User", back_populates="courier_routes")
