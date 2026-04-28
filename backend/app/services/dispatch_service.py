"""
Оркестратор ежедневного распределения заказов.

Шаги:
  1. Загружаем все заказы в статусе 'processing' на выбранную дату.
  2. KMeans: кластеризуем точки доставки → назначаем склад и курьера.
  3. Для каждого кластера запускаем route_optimizer (OR-Tools или Genetic).
  4. Сохраняем CourierRoute в БД, обновляем order.courier_id / route_sequence.
"""

from __future__ import annotations

import time
from datetime import date
from typing import Literal

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order, OrderStatus
from app.models.user import User, UserRole
from app.models.warehouse import Warehouse, WarehouseProduct
from app.models.courier_route import CourierRoute
from app.services.clustering import (
    DeliveryPoint,
    assign_orders_to_warehouses,
    cluster_by_couriers,
)
from app.services.route_optimizer import Stop, optimize_route
from app.services.osrm_service import get_pedestrian_route


async def run_daily_dispatch(
    db: AsyncSession,
    route_date: date,
    algorithm: Literal["ortools", "genetic", "greedy"] = "ortools",
) -> list[CourierRoute]:
    """Полный цикл оптимизации на день. Возвращает список сохранённых маршрутов."""

    t0 = time.perf_counter()

    # ── 1. Загружаем данные ──────────────────────────────────────────────────

    orders_q = await db.execute(
        select(Order).where(Order.status == OrderStatus.processing)
    )
    orders = list(orders_q.scalars().all())

    if not orders:
        return []

    couriers_q = await db.execute(
        select(User).where(User.role == UserRole.courier)
    )
    couriers = list(couriers_q.scalars().all())

    warehouses_q = await db.execute(select(Warehouse))
    warehouses = list(warehouses_q.scalars().all())

    stock_q = await db.execute(select(WarehouseProduct))
    stock_rows = list(stock_q.scalars().all())

    # ── 2. Формируем структуры для алгоритма ────────────────────────────────

    wh_stock: dict[int, dict[int, int]] = {}
    for row in stock_rows:
        wh_stock.setdefault(row.warehouse_id, {})[row.product_id] = row.quantity

    wh_list = [
        {
            "warehouse_id": wh.id,
            "lat": wh.lat,
            "lng": wh.lng,
            "stock": wh_stock.get(wh.id, {}),
        }
        for wh in warehouses
    ]

    # подгружаем product_ids для каждого заказа
    from app.models.order import OrderItem
    items_q = await db.execute(
        select(OrderItem).where(OrderItem.order_id.in_([o.id for o in orders]))
    )
    items = list(items_q.scalars().all())
    order_products: dict[int, list[int]] = {}
    for item in items:
        order_products.setdefault(item.order_id, []).append(item.product_id)

    order_list = [
        {
            "order_id": o.id,
            "lat": o.delivery_lat,
            "lng": o.delivery_lng,
            "product_ids": order_products.get(o.id, []),
        }
        for o in orders
    ]

    # ── 3. KMeans кластеризация ──────────────────────────────────────────────

    delivery_points = assign_orders_to_warehouses(order_list, wh_list)
    n_couriers = max(1, len(couriers))
    clusters = cluster_by_couriers(delivery_points, n_couriers)

    # ── 4. Оптимизация маршрутов ─────────────────────────────────────────────

    courier_map = {i: c for i, c in enumerate(couriers)}
    wh_coords = {wh.id: (wh.lat, wh.lng) for wh in warehouses}

    saved_routes: list[CourierRoute] = []

    for cluster in clusters:
        if not cluster.points:
            continue

        courier = courier_map.get(cluster.courier_index)
        if courier is None:
            courier = couriers[cluster.courier_index % len(couriers)]

        # определяем склад кластера — берём самый часто встречающийся
        from collections import Counter
        wh_id = Counter(p.warehouse_id for p in cluster.points).most_common(1)[0][0]
        depot_lat, depot_lng = wh_coords.get(wh_id, (55.751244, 37.618423))

        stops = [Stop(order_id=None, lat=depot_lat, lng=depot_lng, is_depot=True)]
        for pt in cluster.points:
            stops.append(Stop(order_id=pt.order_id, lat=pt.lat, lng=pt.lng))

        result = optimize_route(stops, algorithm=algorithm, time_limit_sec=10)

        # ── 5. Получаем пешеходный маршрут по дорогам (OSRM) ────────────────
        ordered_waypoints = [(s.lat, s.lng) for s in result.ordered_stops]
        road_polyline, road_distance_m, road_duration_s = await get_pedestrian_route(
            ordered_waypoints
        )

        # ── 6. Сохраняем маршрут ─────────────────────────────────────────────

        # удаляем старый маршрут если есть
        old_q = await db.execute(
            select(CourierRoute).where(
                CourierRoute.courier_id == courier.id,
                CourierRoute.route_date == route_date,
            )
        )
        old = old_q.scalar_one_or_none()
        if old:
            await db.delete(old)

        ordered_ids = [s.order_id for s in result.ordered_stops if s.order_id is not None]

        cr = CourierRoute(
            courier_id=courier.id,
            route_date=route_date,
            ordered_stop_ids=ordered_ids,
            polyline=road_polyline,
            total_distance_km=road_distance_m / 1000,
            estimated_duration_min=road_duration_s / 60,
            algorithm_used=algorithm,
        )
        db.add(cr)

        # обновляем заказы
        for seq, order_id in enumerate(ordered_ids):
            await db.execute(
                update(Order)
                .where(Order.id == order_id)
                .values(courier_id=courier.id, warehouse_id=wh_id, route_sequence=seq)
            )

        await db.flush()
        await db.refresh(cr)
        saved_routes.append(cr)

    await db.commit()
    return saved_routes
