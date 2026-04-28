from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.repositories import product_repo
from app.models.product import Product
from app.models.warehouse import WarehouseProduct
from app.schemas.product import ProductOut, ProductCreate, ProductUpdate
from app.core.security import get_current_user, require_role

router = APIRouter(prefix="/products", tags=["products"])


@router.get("/", response_model=list[ProductOut])
async def list_products(db: AsyncSession = Depends(get_db)):
    return await product_repo.get_all(db)


@router.get("/{product_id}", response_model=ProductOut)
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)):
    p = await product_repo.get(db, product_id)
    if not p:
        raise HTTPException(404, "Product not found")
    return p


@router.post("/", response_model=ProductOut, status_code=201)
async def create_product(
    data: ProductCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_role("admin")),
):
    return await product_repo.create(db, **data.model_dump())


@router.patch("/{product_id}", response_model=ProductOut)
async def update_product(
    product_id: int,
    data: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_role("admin")),
):
    p = await product_repo.update(db, product_id, **data.model_dump(exclude_none=True))
    if not p:
        raise HTTPException(404, "Product not found")
    return p


@router.delete("/{product_id}", status_code=204)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_role("admin")),
):
    if not await product_repo.delete(db, product_id):
        raise HTTPException(404, "Product not found")
