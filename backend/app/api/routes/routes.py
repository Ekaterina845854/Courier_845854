from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import date

from app.db.session import get_db
from app.db.repositories import route_repo
from app.models.courier_route import CourierRoute
from app.schemas.route import CourierRouteOut, RouteOptimizeRequest, RouteOptimizeResult
from app.services.dispatch_service import run_daily_dispatch
from app.core.security import get_current_user, require_role
import time

router = APIRouter(prefix="/routes", tags=["routes"])


@router.get("/", response_model=list[CourierRouteOut])
async def list_routes(
    route_date: date | None = None,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role == "courier":
        if route_date:
            r = await route_repo.get_by_courier_date(db, current_user.id, route_date)
            return [r] if r else []
        result = await db.execute(
            select(CourierRoute).where(CourierRoute.courier_id == current_user.id)
        )
        return result.scalars().all()
    elif current_user.role == "admin":
        q = select(CourierRoute)
        if route_date:
            q = q.where(CourierRoute.route_date == route_date)
        result = await db.execute(q)
        return result.scalars().all()
    else:
        raise HTTPException(403, "Only couriers and admins can view routes")


@router.post("/optimize", response_model=RouteOptimizeResult)
async def optimize_routes(
    data: RouteOptimizeRequest,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_role("admin")),
):
    t0 = time.perf_counter()
    routes = await run_daily_dispatch(db, data.route_date, algorithm=data.algorithm)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    total_orders = sum(len(r.ordered_stop_ids) for r in routes)
    total_dist = sum(r.total_distance_km for r in routes)

    return RouteOptimizeResult(
        routes=[CourierRouteOut.model_validate(r) for r in routes],
        total_orders=total_orders,
        total_distance_km=total_dist,
        algorithm=data.algorithm,
        computation_time_ms=elapsed_ms,
    )


@router.get("/{route_id}", response_model=CourierRouteOut)
async def get_route(
    route_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    r = await route_repo.get(db, route_id)
    if not r:
        raise HTTPException(404, "Route not found")
    if current_user.role == "courier" and r.courier_id != current_user.id:
        raise HTTPException(403, "Not your route")
    return r
