from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.repositories import warehouse_repo
from app.models.warehouse import Warehouse, WarehouseProduct
from app.schemas.warehouse import WarehouseOut, WarehouseCreate, WarehouseStockUpdate
from app.core.security import require_role

router = APIRouter(prefix="/warehouses", tags=["warehouses"])


@router.get("/", response_model=list[WarehouseOut])
async def list_warehouses(db: AsyncSession = Depends(get_db)):
    return await warehouse_repo.get_all(db)


@router.post("/", response_model=WarehouseOut, status_code=201)
async def create_warehouse(
    data: WarehouseCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_role("admin")),
):
    return await warehouse_repo.create(db, **data.model_dump())


@router.get("/{warehouse_id}/stock")
async def get_stock(warehouse_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(WarehouseProduct).where(WarehouseProduct.warehouse_id == warehouse_id)
    )
    rows = result.scalars().all()
    return [{"product_id": r.product_id, "quantity": r.quantity} for r in rows]


@router.put("/{warehouse_id}/stock")
async def update_stock(
    warehouse_id: int,
    data: WarehouseStockUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_role("admin")),
):
    result = await db.execute(
        select(WarehouseProduct).where(
            WarehouseProduct.warehouse_id == warehouse_id,
            WarehouseProduct.product_id == data.product_id,
        )
    )
    row = result.scalar_one_or_none()
    if row:
        row.quantity = data.quantity
    else:
        row = WarehouseProduct(
            warehouse_id=warehouse_id,
            product_id=data.product_id,
            quantity=data.quantity,
        )
        db.add(row)
    await db.commit()
    return {"warehouse_id": warehouse_id, "product_id": data.product_id, "quantity": data.quantity}
