"""
Оптимизация маршрута одного курьера.

Задача: TSP (Travelling Salesman Problem) / VRP — найти кратчайший
порядок объезда точек доставки.

Реализованы три алгоритма:
  1. ortools  — CP-SAT / Routing solver из Google OR-Tools (точный, до ~200 точек)
  2. genetic   — генетический алгоритм (DEAP), хорошо масштабируется
  3. greedy    — жадный ближайший сосед (быстрый baseline)

Все алгоритмы принимают одинаковый ввод и возвращают RouteResult.
"""

from __future__ import annotations

import time
import random
from dataclasses import dataclass, field
from typing import Literal

import numpy as np

from app.services.clustering import build_distance_matrix


# ─────────────────────────────────────────────────────────────────────────────
# Типы данных
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Stop:
    """Точка маршрута — склад (depot) или точка доставки."""
    order_id: int | None   # None для склада
    lat: float
    lng: float
    is_depot: bool = False


@dataclass
class RouteResult:
    ordered_stops: list[Stop]           # порядок объезда (без возврата на склад)
    total_distance_m: float             # общая длина маршрута, м
    computation_time_ms: float
    algorithm: str
    polyline: list[list[float]] = field(default_factory=list)   # [[lat,lng], ...]

    @property
    def total_distance_km(self) -> float:
        return self.total_distance_m / 1000

    @property
    def estimated_duration_min(self) -> float:
        # 30 км/ч средняя скорость + 5 мин на каждую остановку
        return (self.total_distance_km / 30) * 60 + len(self.ordered_stops) * 5


# ─────────────────────────────────────────────────────────────────────────────
# Публичный API
# ─────────────────────────────────────────────────────────────────────────────

def optimize_route(
    stops: list[Stop],
    algorithm: Literal["ortools", "genetic", "greedy"] = "ortools",
    time_limit_sec: int = 10,
) -> RouteResult:
    """
    Оптимизирует порядок объезда точек для одного курьера.

    stops[0] должен быть складом (depot), остальные — точки доставки.
    """
    if len(stops) <= 1:
        return RouteResult(stops, 0.0, 0.0, algorithm, [[s.lat, s.lng] for s in stops])

    points = [(s.lat, s.lng) for s in stops]
    dist_matrix = build_distance_matrix(points)

    t0 = time.perf_counter()

    if algorithm == "ortools":
        ordered_indices = _solve_ortools(dist_matrix, time_limit_sec)
    elif algorithm == "genetic":
        ordered_indices = _solve_genetic(dist_matrix)
    else:
        ordered_indices = _solve_greedy(dist_matrix)

    elapsed_ms = (time.perf_counter() - t0) * 1000

    ordered_stops = [stops[i] for i in ordered_indices]
    total_dist = _route_distance(ordered_indices, dist_matrix)
    polyline = [[s.lat, s.lng] for s in ordered_stops]

    return RouteResult(ordered_stops, total_dist, elapsed_ms, algorithm, polyline)


# ─────────────────────────────────────────────────────────────────────────────
# OR-Tools (CP-SAT Routing)
# ─────────────────────────────────────────────────────────────────────────────

def _solve_ortools(dist_matrix: np.ndarray, time_limit_sec: int = 10) -> list[int]:
    """
    Решает TSP через Google OR-Tools Routing.

    Настройки:
    - AUTOMATIC стратегия первого решения
    - GUIDED_LOCAL_SEARCH мета-эвристика
    - жёсткий лимит времени time_limit_sec
    """
    from ortools.constraint_solver import routing_enums_pb2, pywrapcp

    n = len(dist_matrix)
    manager = pywrapcp.RoutingIndexManager(n, 1, 0)   # n узлов, 1 машина, депо = 0
    routing = pywrapcp.RoutingModel(manager)

    def distance_callback(from_idx, to_idx):
        i = manager.IndexToNode(from_idx)
        j = manager.IndexToNode(to_idx)
        return int(dist_matrix[i][j])

    transit_callback_index = routing.RegisterTransitCallback(distance_callback)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)

    search_params = pywrapcp.DefaultRoutingSearchParameters()
    search_params.first_solution_strategy = (
        routing_enums_pb2.FirstSolutionStrategy.AUTOMATIC
    )
    search_params.local_search_metaheuristic = (
        routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    )
    search_params.time_limit.seconds = time_limit_sec
    search_params.log_search = False

    solution = routing.SolveWithParameters(search_params)

    if solution is None:
        # fallback: жадный порядок
        return _solve_greedy(dist_matrix)

    # извлекаем маршрут
    route: list[int] = []
    index = routing.Start(0)
    while not routing.IsEnd(index):
        route.append(manager.IndexToNode(index))
        index = solution.Value(routing.NextVar(index))

    return route


# ─────────────────────────────────────────────────────────────────────────────
# Генетический алгоритм (DEAP)
# ─────────────────────────────────────────────────────────────────────────────

def _solve_genetic(
    dist_matrix: np.ndarray,
    pop_size: int = 200,
    n_generations: int = 500,
    cx_prob: float = 0.8,
    mut_prob: float = 0.2,
    tournament_size: int = 5,
    seed: int = 42,
) -> list[int]:
    """
    TSP через генетический алгоритм (DEAP).

    Хромосома — перестановка индексов узлов [1..n-1] (депо = 0 фиксировано).
    Операторы:
    - OX (Order Crossover) — сохраняет относительный порядок генов
    - инверсионная мутация — инвертирует случайный подотрезок
    - турнирная селекция
    """
    from deap import base, creator, tools, algorithms

    n = len(dist_matrix)
    nodes = list(range(1, n))  # все узлы кроме депо

    random.seed(seed)
    np.random.seed(seed)

    # DEAP требует создания типов через creator — оборачиваем в try чтобы не падать при повторном вызове
    if not hasattr(creator, "FitnessMin"):
        creator.create("FitnessMin", base.Fitness, weights=(-1.0,))
    if not hasattr(creator, "Individual"):
        creator.create("Individual", list, fitness=creator.FitnessMin)

    toolbox = base.Toolbox()
    toolbox.register("indices", random.sample, nodes, len(nodes))
    toolbox.register("individual", tools.initIterate, creator.Individual, toolbox.indices)
    toolbox.register("population", tools.initRepeat, list, toolbox.individual)

    def evaluate(individual: list[int]) -> tuple[float]:
        route = [0] + individual + [0]  # depot → stops → depot
        return (sum(dist_matrix[route[i]][route[i + 1]] for i in range(len(route) - 1)),)

    def cx_order(ind1: list[int], ind2: list[int]):
        """OX — Order Crossover для перестановок."""
        size = len(ind1)
        a, b = sorted(random.sample(range(size), 2))
        child1 = [None] * size
        child2 = [None] * size
        child1[a:b] = ind1[a:b]
        child2[a:b] = ind2[a:b]

        def fill(child, donor):
            pos = b
            for gene in donor[b:] + donor[:b]:
                if gene not in child:
                    child[pos % size] = gene
                    pos += 1

        fill(child1, ind2)
        fill(child2, ind1)
        ind1[:] = child1
        ind2[:] = child2
        return ind1, ind2

    def mut_inversion(individual: list[int]):
        """Инверсионная мутация: инвертирует подотрезок."""
        a, b = sorted(random.sample(range(len(individual)), 2))
        individual[a:b + 1] = individual[a:b + 1][::-1]
        return (individual,)

    toolbox.register("evaluate", evaluate)
    toolbox.register("mate", cx_order)
    toolbox.register("mutate", mut_inversion)
    toolbox.register("select", tools.selTournament, tournsize=tournament_size)

    pop = toolbox.population(n=pop_size)
    hof = tools.HallOfFame(1)

    # эволюция
    algorithms.eaSimple(
        pop, toolbox,
        cxpb=cx_prob, mutpb=mut_prob, ngen=n_generations,
        halloffame=hof, verbose=False,
    )

    best = hof[0]
    return [0] + list(best)   # depot всегда первый


# ─────────────────────────────────────────────────────────────────────────────
# Greedy Nearest Neighbor (baseline)
# ─────────────────────────────────────────────────────────────────────────────

def _solve_greedy(dist_matrix: np.ndarray) -> list[int]:
    """Жадный ближайший сосед, стартует из узла 0 (депо)."""
    n = len(dist_matrix)
    visited = [False] * n
    route = [0]
    visited[0] = True

    for _ in range(n - 1):
        current = route[-1]
        nearest = min(
            (j for j in range(n) if not visited[j]),
            key=lambda j: dist_matrix[current][j],
        )
        route.append(nearest)
        visited[nearest] = True

    return route


# ─────────────────────────────────────────────────────────────────────────────
# Вспомогательные функции
# ─────────────────────────────────────────────────────────────────────────────

def _route_distance(indices: list[int], dist_matrix: np.ndarray) -> float:
    total = 0.0
    for i in range(len(indices) - 1):
        total += dist_matrix[indices[i]][indices[i + 1]]
    # возврат на склад
    if indices:
        total += dist_matrix[indices[-1]][indices[0]]
    return total
