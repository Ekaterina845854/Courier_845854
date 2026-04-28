from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.db.repositories import order_repo, product_repo
from app.models.order import Order, OrderItem, OrderStatus
from app.schemas.order import OrderCreate, OrderOut, OrderUpdate
from app.core.security import get_current_user, require_role

router = APIRouter(prefix="/orders", tags=["orders"])


async def _load_order(db: AsyncSession, order_id: int) -> Order:
    result = await db.execute(
        select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(404, "Order not found")
    return order


@router.get("/", response_model=list[OrderOut])
async def list_orders(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role == "admin":
        result = await db.execute(select(Order).options(selectinload(Order.items)))
        return result.scalars().all()
    elif current_user.role == "courier":
        result = await db.execute(
            select(Order).options(selectinload(Order.items))
            .where(Order.courier_id == current_user.id)
        )
        return result.scalars().all()
    else:
        result = await db.execute(
            select(Order).options(selectinload(Order.items))
            .where(Order.user_id == current_user.id)
        )
        return result.scalars().all()


@router.get("/{order_id}", response_model=OrderOut)
async def get_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    order = await _load_order(db, order_id)
    if current_user.role not in ("admin", "courier") and order.user_id != current_user.id:
        raise HTTPException(403, "Not your order")
    return order


@router.post("/", response_model=OrderOut, status_code=201)
async def create_order(
    data: OrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    order = Order(
        user_id=current_user.id,
        delivery_lat=data.delivery_lat,
        delivery_lng=data.delivery_lng,
        delivery_address=data.delivery_address,
        status=OrderStatus.processing,  # сразу в очередь для курьеров/admin
    )
    db.add(order)
    await db.flush()

    for item_data in data.items:
        product = await product_repo.get(db, item_data.product_id)
        if not product:
            raise HTTPException(400, f"Product {item_data.product_id} not found")
        item = OrderItem(
            order_id=order.id,
            product_id=item_data.product_id,
            quantity=item_data.quantity,
            price_at_order=float(product.price),
        )
        db.add(item)

    await db.commit()
    return await _load_order(db, order.id)


@router.patch("/{order_id}", response_model=OrderOut)
async def update_order(
    order_id: int,
    data: OrderUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    order = await _load_order(db, order_id)

    if current_user.role == "courier":
        # курьер может только менять статус своего заказа
        if order.courier_id != current_user.id:
            raise HTTPException(403, "Not your order")
        if data.status not in (OrderStatus.in_transit, OrderStatus.delivered):
            raise HTTPException(403, "Courier can only set in_transit or delivered")
        order.status = data.status
    elif current_user.role == "admin":
        if data.status:
            order.status = data.status
        if data.courier_id is not None:
            order.courier_id = data.courier_id
        if data.warehouse_id is not None:
            order.warehouse_id = data.warehouse_id
    else:
        raise HTTPException(403, "Insufficient permissions")

    await db.commit()
    return await _load_order(db, order_id)
