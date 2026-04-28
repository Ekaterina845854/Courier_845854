from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import TypeVar, Generic, Type, Any

from app.db.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepo(Generic[ModelT]):
    def __init__(self, model: Type[ModelT]):
        self.model = model

    async def get(self, db: AsyncSession, id: int) -> ModelT | None:
        return await db.get(self.model, id)

    async def get_all(self, db: AsyncSession) -> list[ModelT]:
        result = await db.execute(select(self.model))
        return list(result.scalars().all())

    async def create(self, db: AsyncSession, **kwargs) -> ModelT:
        obj = self.model(**kwargs)
        db.add(obj)
        await db.commit()
        await db.refresh(obj)
        return obj

    async def update(self, db: AsyncSession, id: int, **kwargs) -> ModelT | None:
        await db.execute(update(self.model).where(self.model.id == id).values(**kwargs))
        await db.commit()
        return await self.get(db, id)

    async def delete(self, db: AsyncSession, id: int) -> bool:
        obj = await self.get(db, id)
        if obj is None:
            return False
        await db.delete(obj)
        await db.commit()
        return True


# конкретные репозитории
from app.models.user import User
from app.models.product import Product
from app.models.warehouse import Warehouse, WarehouseProduct
from app.models.order import Order, OrderItem
from app.models.courier_route import CourierRoute


class UserRepo(BaseRepo[User]):
    async def get_by_email(self, db: AsyncSession, email: str) -> User | None:
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_by_role(self, db: AsyncSession, role: str) -> list[User]:
        result = await db.execute(select(User).where(User.role == role))
        return list(result.scalars().all())


class OrderRepo(BaseRepo[Order]):
    async def get_by_user(self, db: AsyncSession, user_id: int) -> list[Order]:
        result = await db.execute(
            select(Order).where(Order.user_id == user_id).order_by(Order.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_by_courier(self, db: AsyncSession, courier_id: int) -> list[Order]:
        result = await db.execute(
            select(Order).where(Order.courier_id == courier_id)
        )
        return list(result.scalars().all())

    async def get_pending(self, db: AsyncSession) -> list[Order]:
        from app.models.order import OrderStatus
        result = await db.execute(
            select(Order).where(Order.status == OrderStatus.pending)
        )
        return list(result.scalars().all())

    async def get_processing(self, db: AsyncSession) -> list[Order]:
        from app.models.order import OrderStatus
        result = await db.execute(
            select(Order).where(Order.status.in_([OrderStatus.processing, OrderStatus.in_transit]))
        )
        return list(result.scalars().all())


class WarehouseRepo(BaseRepo[Warehouse]):
    async def get_product_stock(self, db: AsyncSession, warehouse_id: int, product_id: int) -> int:
        result = await db.execute(
            select(WarehouseProduct.quantity).where(
                WarehouseProduct.warehouse_id == warehouse_id,
                WarehouseProduct.product_id == product_id,
            )
        )
        row = result.scalar_one_or_none()
        return row or 0


class CourierRouteRepo(BaseRepo[CourierRoute]):
    async def get_by_courier_date(self, db: AsyncSession, courier_id: int, route_date) -> CourierRoute | None:
        result = await db.execute(
            select(CourierRoute).where(
                CourierRoute.courier_id == courier_id,
                CourierRoute.route_date == route_date,
            )
        )
        return result.scalar_one_or_none()

    async def get_all_today(self, db: AsyncSession, route_date) -> list[CourierRoute]:
        result = await db.execute(
            select(CourierRoute).where(CourierRoute.route_date == route_date)
        )
        return list(result.scalars().all())


user_repo = UserRepo(User)
order_repo = OrderRepo(Order)
warehouse_repo = WarehouseRepo(Warehouse)
route_repo = CourierRouteRepo(CourierRoute)
product_repo = BaseRepo(Product)
