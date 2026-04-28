import api from "./client";
import { Order, Product, Warehouse, CourierRoute, User, OrderStatus } from "../types";

// ── Auth ─────────────────────────────────────────────────────────────────────
export const authApi = {
  login: (email: string, password: string) =>
    api.post<{ access_token: string; user: User }>("/auth/token", new URLSearchParams({
      username: email, password,
    }), { headers: { "Content-Type": "application/x-www-form-urlencoded" } }),

  register: (data: { email: string; password: string; name: string; role?: string }) =>
    api.post<User>("/auth/register", data),
};

// ── Products ─────────────────────────────────────────────────────────────────
export const productsApi = {
  list: () => api.get<Product[]>("/products/"),
  get: (id: number) => api.get<Product>(`/products/${id}`),
  create: (data: Omit<Product, "id">) => api.post<Product>("/products/", data),
  update: (id: number, data: Partial<Product>) => api.patch<Product>(`/products/${id}`, data),
  delete: (id: number) => api.delete(`/products/${id}`),
};

// ── Warehouses ────────────────────────────────────────────────────────────────
export const warehousesApi = {
  list: () => api.get<Warehouse[]>("/warehouses/"),
  getStock: (id: number) => api.get<{ product_id: number; quantity: number }[]>(`/warehouses/${id}/stock`),
  updateStock: (id: number, data: { product_id: number; quantity: number }) =>
    api.put(`/warehouses/${id}/stock`, data),
};

// ── Orders ────────────────────────────────────────────────────────────────────
export const ordersApi = {
  list: () => api.get<Order[]>("/orders/"),
  get: (id: number) => api.get<Order>(`/orders/${id}`),
  create: (data: {
    delivery_lat: number;
    delivery_lng: number;
    delivery_address: string;
    items: { product_id: number; quantity: number }[];
  }) => api.post<Order>("/orders/", data),
  updateStatus: (id: number, status: OrderStatus) =>
    api.patch<Order>(`/orders/${id}`, { status }),
};

// ── Routes ────────────────────────────────────────────────────────────────────
export const routesApi = {
  list: (date?: string) =>
    api.get<CourierRoute[]>("/routes/", { params: date ? { route_date: date } : {} }),
  optimize: (route_date: string, algorithm: "ortools" | "genetic" | "greedy" = "ortools") =>
    api.post<{ routes: CourierRoute[]; total_orders: number; total_distance_km: number; computation_time_ms: number }>(
      "/routes/optimize", { route_date, algorithm }
    ),
};

// ── Users ─────────────────────────────────────────────────────────────────────
export const usersApi = {
  me: () => api.get<User>("/users/me"),
  list: () => api.get<User[]>("/users/"),
  couriers: () => api.get<User[]>("/users/couriers"),
};
