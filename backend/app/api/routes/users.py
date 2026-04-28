from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.repositories import user_repo
from app.schemas.user import UserOut
from app.core.security import get_current_user, require_role

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
async def me(current_user=Depends(get_current_user)):
    return current_user


@router.get("/", response_model=list[UserOut])
async def list_users(
    db: AsyncSession = Depends(get_db),
    _=Depends(require_role("admin")),
):
    return await user_repo.get_all(db)


@router.get("/couriers", response_model=list[UserOut])
async def list_couriers(
    db: AsyncSession = Depends(get_db),
    _=Depends(require_role("admin")),
):
    return await user_repo.get_by_role(db, "courier")
