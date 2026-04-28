export type UserRole = "admin" | "courier" | "user";

export interface User {
  id: number;
  email: string;
  name: string;
  role: UserRole;
  phone: string | null;
}

export type OrderStatus = "pending" | "processing" | "in_transit" | "delivered" | "cancelled";

export interface OrderItem {
  product_id: number;
  quantity: number;
  price_at_order: number;
}

export interface Order {
  id: number;
  user_id: number;
  courier_id: number | null;
  warehouse_id: number | null;
  status: OrderStatus;
  delivery_lat: number;
  delivery_lng: number;
  delivery_address: string;
  route_sequence: number | null;
  created_at: string;
  items: OrderItem[];
}

export interface Product {
  id: number;
  name: string;
  description: string | null;
  price: number;
  category: string;
  image_url: string | null;
  weight_kg: number;
}

export interface Warehouse {
  id: number;
  name: string;
  address: string;
  lat: number;
  lng: number;
}

export interface CourierRoute {
  id: number;
  courier_id: number;
  route_date: string;
  ordered_stop_ids: number[];
  polyline: [number, number][];
  total_distance_km: number;
  estimated_duration_min: number;
  algorithm_used: string;
}

export interface CartItem {
  product: Product;
  quantity: number;
}
