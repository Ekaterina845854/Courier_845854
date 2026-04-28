"""
KMeans-кластеризация точек доставки по складам и курьерам.

Логика:
1. Для каждого заказа ищем ближайший склад, у которого есть нужные товары.
2. Точки доставки, обслуживаемые с одного склада, кластеризуем по числу курьеров (KMeans).
3. Каждый кластер = маршрут одного курьера.
"""

import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from typing import NamedTuple


class DeliveryPoint(NamedTuple):
    order_id: int
    lat: float
    lng: float
    warehouse_id: int


class Cluster(NamedTuple):
    courier_index: int
    points: list[DeliveryPoint]
    centroid_lat: float
    centroid_lng: float


def assign_orders_to_warehouses(
    orders: list[dict],          # {"order_id", "lat", "lng", "product_ids": [...]}
    warehouses: list[dict],      # {"warehouse_id", "lat", "lng", "stock": {product_id: qty}}
) -> list[DeliveryPoint]:
    """Назначает каждый заказ ближайшему складу с нужными товарами."""
    result: list[DeliveryPoint] = []

    for order in orders:
        best_wh = None
        best_dist = float("inf")

        for wh in warehouses:
            # проверяем, что на складе есть все товары
            has_all = all(wh["stock"].get(pid, 0) > 0 for pid in order["product_ids"])
            if not has_all:
                continue

            dist = _haversine(order["lat"], order["lng"], wh["lat"], wh["lng"])
            if dist < best_dist:
                best_dist = dist
                best_wh = wh

        if best_wh is None:
            # fallback: берём ближайший склад без проверки стока
            best_wh = min(warehouses, key=lambda w: _haversine(order["lat"], order["lng"], w["lat"], w["lng"]))

        result.append(DeliveryPoint(order["order_id"], order["lat"], order["lng"], best_wh["warehouse_id"]))

    return result


def cluster_by_couriers(
    points: list[DeliveryPoint],
    n_couriers: int,
    random_state: int = 42,
) -> list[Cluster]:
    """KMeans разбивает точки на n_couriers кластеров."""
    if not points:
        return []

    n = min(n_couriers, len(points))
    coords = np.array([[p.lat, p.lng] for p in points])

    # нормируем: градусы широты и долготы имеют разный масштаб вблизи экватора
    scaler = StandardScaler()
    coords_scaled = scaler.fit_transform(coords)

    km = KMeans(n_clusters=n, random_state=random_state, n_init=10)
    labels = km.fit_predict(coords_scaled)

    clusters: dict[int, list[DeliveryPoint]] = {}
    for label, point in zip(labels, points):
        clusters.setdefault(label, []).append(point)

    result: list[Cluster] = []
    for idx, (label, pts) in enumerate(clusters.items()):
        centroid = np.mean([[p.lat, p.lng] for p in pts], axis=0)
        result.append(Cluster(idx, pts, float(centroid[0]), float(centroid[1])))

    return result


def _haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Расстояние в км между двумя точками (формула Haversine)."""
    R = 6371.0
    dlat = np.radians(lat2 - lat1)
    dlng = np.radians(lng2 - lng1)
    a = np.sin(dlat / 2) ** 2 + np.cos(np.radians(lat1)) * np.cos(np.radians(lat2)) * np.sin(dlng / 2) ** 2
    return R * 2 * np.arcsin(np.sqrt(a))


def build_distance_matrix(points: list[tuple[float, float]]) -> np.ndarray:
    """Матрица попарных расстояний Haversine (в метрах для OR-Tools)."""
    n = len(points)
    matrix = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i != j:
                matrix[i][j] = int(_haversine(*points[i], *points[j]) * 1000)
    return matrix
