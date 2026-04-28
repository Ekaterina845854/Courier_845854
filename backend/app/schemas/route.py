from pydantic import BaseModel
from datetime import date
from typing import Literal


class RouteOptimizeRequest(BaseModel):
    route_date: date
    algorithm: Literal["ortools", "genetic", "greedy"] = "ortools"


class CourierRouteOut(BaseModel):
    id: int
    courier_id: int
    route_date: date
    ordered_stop_ids: list[int]
    polyline: list[list[float]]
    total_distance_km: float
    estimated_duration_min: float
    algorithm_used: str

    model_config = {"from_attributes": True}


class RouteOptimizeResult(BaseModel):
    routes: list[CourierRouteOut]
    total_orders: int
    total_distance_km: float
    algorithm: str
    computation_time_ms: float
