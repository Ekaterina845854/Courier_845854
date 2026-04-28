"""
Клиент к OSRM public demo server для получения пешеходных маршрутов.

API: http://router.project-osrm.org/route/v1/foot/{coordinates}
     ?overview=full&geometries=geojson

coordinates = "lng1,lat1;lng2,lat2;..."  (обратите внимание: lng перед lat — GeoJSON порядок)
"""

from __future__ import annotations

import logging
import math

import httpx

logger = logging.getLogger(__name__)

OSRM_BASE = "http://router.project-osrm.org/route/v1/foot"
# Максимум точек на один запрос (лимит OSRM demo сервера)
_MAX_WAYPOINTS = 100


async def get_pedestrian_route(
    waypoints: list[tuple[float, float]],  # [(lat, lng), ...]
) -> tuple[list[list[float]], float, float]:
    """
    Запрашивает пешеходный маршрут через OSRM.

    Returns:
        polyline  — [[lat, lng], ...] вдоль реальных дорог
        distance_m — суммарная дистанция в метрах
        duration_s — время в секундах
    При ошибке — возвращает прямые линии + Haversine-расстояние.
    """
    if len(waypoints) < 2:
        return [[lat, lng] for lat, lng in waypoints], 0.0, 0.0

    # OSRM принимает max _MAX_WAYPOINTS точек; при превышении разбиваем на сегменты
    if len(waypoints) > _MAX_WAYPOINTS:
        return await _get_route_chunked(waypoints)

    coords_str = ";".join(f"{lng},{lat}" for lat, lng in waypoints)
    url = f"{OSRM_BASE}/{coords_str}"

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(
                url,
                params={"overview": "full", "geometries": "geojson"},
            )
            resp.raise_for_status()
            data = resp.json()

        route = data["routes"][0]
        # GeoJSON: [lng, lat] → нам нужен [lat, lng]
        polyline = [[c[1], c[0]] for c in route["geometry"]["coordinates"]]
        return polyline, route["distance"], route["duration"]

    except Exception as exc:
        logger.warning("OSRM request failed (%s). Falling back to straight lines.", exc)
        return _fallback(waypoints)


async def _get_route_chunked(
    waypoints: list[tuple[float, float]],
) -> tuple[list[list[float]], float, float]:
    """Разбивает длинный маршрут на сегменты по _MAX_WAYPOINTS точек."""
    full_polyline: list[list[float]] = []
    total_dist = 0.0
    total_dur = 0.0

    step = _MAX_WAYPOINTS - 1  # пересечение — последняя точка предыдущего куска
    for i in range(0, len(waypoints) - 1, step):
        chunk = waypoints[i : i + _MAX_WAYPOINTS]
        poly, dist, dur = await get_pedestrian_route(chunk)
        if full_polyline:
            full_polyline.extend(poly[1:])  # не дублируем стыковую точку
        else:
            full_polyline.extend(poly)
        total_dist += dist
        total_dur += dur

    return full_polyline, total_dist, total_dur


def _fallback(
    waypoints: list[tuple[float, float]],
) -> tuple[list[list[float]], float, float]:
    """Прямые линии + Haversine-расстояние как запасной вариант."""
    polyline = [[lat, lng] for lat, lng in waypoints]
    dist = sum(
        _haversine(waypoints[i], waypoints[i + 1])
        for i in range(len(waypoints) - 1)
    )
    duration = dist / 1.4  # ~1.4 м/с средняя пешеходная скорость
    return polyline, dist, duration


def _haversine(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Расстояние между двумя точками (lat, lng) в метрах."""
    R = 6_371_000
    lat1, lon1 = math.radians(a[0]), math.radians(a[1])
    lat2, lon2 = math.radians(b[0]), math.radians(b[1])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a_ = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return R * 2 * math.asin(math.sqrt(a_))
