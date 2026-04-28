import { useEffect, useState } from "react";
import { MapContainer, TileLayer, Marker, Polyline, Popup, CircleMarker } from "react-leaflet";
import L from "leaflet";
import { useNavigate } from "react-router-dom";
import { routesApi, ordersApi, usersApi, productsApi, warehousesApi } from "../api";
import { CourierRoute, Order, User, Product, Warehouse } from "../types";
import { useAuthStore } from "../store/authStore";

delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
});

const ROUTE_COLORS = ["#4a6cf7", "#e53e3e", "#38a169", "#d69e2e", "#805ad5", "#00b5d8"];

type Tab = "map" | "orders" | "products" | "warehouses";

export default function AdminPage() {
  const [tab, setTab] = useState<Tab>("map");
  const [routes, setRoutes] = useState<CourierRoute[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [couriers, setCouriers] = useState<User[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [warehouses, setWarehouses] = useState<Warehouse[]>([]);
  const [algorithm, setAlgorithm] = useState<"ortools" | "genetic" | "greedy">("ortools");
  const [optimizing, setOptimizing] = useState(false);
  const [optimizeResult, setOptimizeResult] = useState<{ total_distance_km: number; computation_time_ms: number } | null>(null);
  const { logout } = useAuthStore();
  const navigate = useNavigate();
  const today = new Date().toISOString().slice(0, 10);

  useEffect(() => {
    Promise.all([
      routesApi.list(today),
      ordersApi.list(),
      usersApi.couriers(),
      productsApi.list(),
      warehousesApi.list(),
    ]).then(([r, o, c, p, w]) => {
      setRoutes(r.data);
      setOrders(o.data);
      setCouriers(c.data);
      setProducts(p.data);
      setWarehouses(w.data);
    });
  }, []);

  const courierMap = new Map(couriers.map((c) => [c.id, c]));

  const runOptimize = async () => {
    setOptimizing(true);
    try {
      const { data } = await routesApi.optimize(today, algorithm);
      setRoutes(data.routes);
      setOptimizeResult({ total_distance_km: data.total_distance_km, computation_time_ms: data.computation_time_ms });
      const ordersRes = await ordersApi.list();
      setOrders(ordersRes.data);
    } finally {
      setOptimizing(false);
    }
  };

  const statusLabel = (s: string) =>
    ({ delivered: "Доставлен", in_transit: "В пути", processing: "В обработке", pending: "Ожидает" }[s] || s);

  return (
    <div style={styles.page}>
      <header style={styles.header}>
        <span style={styles.logo}>Courier · Admin</span>
        <nav style={styles.nav}>
          {(["map", "orders", "products", "warehouses"] as Tab[]).map((t) => (
            <button
              key={t}
              style={{ ...styles.navBtn, ...(tab === t ? styles.navActive : {}) }}
              onClick={() => setTab(t)}
            >
              {{ map: "Карта", orders: "Заказы", products: "Товары", warehouses: "Склады" }[t]}
            </button>
          ))}
        </nav>
        <button style={styles.logoutBtn} onClick={() => { logout(); navigate("/login"); }}>Выйти</button>
      </header>

      {tab === "map" && (
        <div style={styles.mapLayout}>
          {/* Панель управления */}
          <div style={styles.controlPanel}>
            <h3 style={styles.panelTitle}>Оптимизация маршрутов</h3>
            <p style={styles.panelSub}>Дата: {today}</p>

            <label style={styles.label}>Алгоритм</label>
            <select style={styles.select} value={algorithm} onChange={(e) => setAlgorithm(e.target.value as any)}>
              <option value="ortools">OR-Tools (точный)</option>
              <option value="genetic">Генетический алгоритм</option>
              <option value="greedy">Жадный (быстрый)</option>
            </select>

            <button
              style={{ ...styles.optimizeBtn, opacity: optimizing ? 0.6 : 1 }}
              onClick={runOptimize}
              disabled={optimizing}
            >
              {optimizing ? "⟳ Оптимизация..." : "▶ Запустить оптимизацию"}
            </button>

            {optimizeResult && (
              <div style={styles.resultBox}>
                <div>Дистанция: <b>{optimizeResult.total_distance_km.toFixed(1)} км</b></div>
                <div>Время расчёта: <b>{optimizeResult.computation_time_ms.toFixed(0)} мс</b></div>
                <div>Маршрутов: <b>{routes.length}</b></div>
              </div>
            )}

            <h4 style={{ marginTop: 20, marginBottom: 10 }}>Курьеры</h4>
            {routes.map((r, idx) => {
              const courier = courierMap.get(r.courier_id);
              return (
                <div key={r.id} style={styles.courierRow}>
                  <span style={{ ...styles.colorDot, background: ROUTE_COLORS[idx % ROUTE_COLORS.length] }} />
                  <div>
                    <div style={styles.courierName}>{courier?.name || `Курьер ${r.courier_id}`}</div>
                    <div style={styles.courierMeta}>
                      {r.ordered_stop_ids.length} точек · {r.total_distance_km.toFixed(1)} км
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Карта */}
          <MapContainer center={[55.751244, 37.618423]} zoom={10} style={{ flex: 1 }}>
            <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />

            {/* Склады */}
            {warehouses.map((wh) => (
              <CircleMarker key={wh.id} center={[wh.lat, wh.lng]} radius={10} color="#1a1a2e" fillColor="#1a1a2e" fillOpacity={0.9}>
                <Popup><b>{wh.name}</b><br />{wh.address}</Popup>
              </CircleMarker>
            ))}

            {/* Маршруты курьеров */}
            {routes.map((r, idx) => (
              <Polyline
                key={r.id}
                positions={r.polyline}
                color={ROUTE_COLORS[idx % ROUTE_COLORS.length]}
                weight={3}
              />
            ))}

            {/* Заказы */}
            {orders.map((o) => (
              <CircleMarker
                key={o.id}
                center={[o.delivery_lat, o.delivery_lng]}
                radius={6}
                color={o.status === "delivered" ? "#38a169" : "#4a6cf7"}
                fillColor={o.status === "delivered" ? "#38a169" : "#4a6cf7"}
                fillOpacity={0.8}
              >
                <Popup>
                  <b>{o.delivery_address}</b><br />
                  {statusLabel(o.status)}<br />
                  {o.courier_id && `Курьер: ${courierMap.get(o.courier_id)?.name || o.courier_id}`}
                </Popup>
              </CircleMarker>
            ))}
          </MapContainer>
        </div>
      )}

      {tab === "orders" && (
        <div style={styles.tableWrap}>
          <h2 style={styles.tableTitle}>Все заказы ({orders.length})</h2>
          <table style={styles.table}>
            <thead>
              <tr>
                {["ID", "Пользователь", "Адрес", "Статус", "Курьер", "Склад", "Создан"].map((h) => (
                  <th key={h} style={styles.th}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {orders.map((o) => (
                <tr key={o.id}>
                  <td style={styles.td}>{o.id}</td>
                  <td style={styles.td}>{o.user_id}</td>
                  <td style={styles.td}>{o.delivery_address}</td>
                  <td style={styles.td}><span style={{ ...styles.badge, background: o.status === "delivered" ? "#38a169" : "#4a6cf7" }}>{statusLabel(o.status)}</span></td>
                  <td style={styles.td}>{o.courier_id ? courierMap.get(o.courier_id)?.name || o.courier_id : "—"}</td>
                  <td style={styles.td}>{o.warehouse_id || "—"}</td>
                  <td style={styles.td}>{new Date(o.created_at).toLocaleDateString("ru-RU")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "products" && (
        <div style={styles.tableWrap}>
          <h2 style={styles.tableTitle}>Товары ({products.length})</h2>
          <table style={styles.table}>
            <thead>
              <tr>
                {["ID", "Название", "Категория", "Цена", "Вес"].map((h) => (
                  <th key={h} style={styles.th}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {products.map((p) => (
                <tr key={p.id}>
                  <td style={styles.td}>{p.id}</td>
                  <td style={styles.td}>{p.name}</td>
                  <td style={styles.td}>{p.category}</td>
                  <td style={styles.td}>{Number(p.price).toLocaleString("ru-RU")} ₽</td>
                  <td style={styles.td}>{p.weight_kg} кг</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "warehouses" && (
        <div style={styles.tableWrap}>
          <h2 style={styles.tableTitle}>Склады ({warehouses.length})</h2>
          <table style={styles.table}>
            <thead>
              <tr>
                {["ID", "Название", "Адрес", "Координаты"].map((h) => (
                  <th key={h} style={styles.th}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {warehouses.map((w) => (
                <tr key={w.id}>
                  <td style={styles.td}>{w.id}</td>
                  <td style={styles.td}>{w.name}</td>
                  <td style={styles.td}>{w.address}</td>
                  <td style={styles.td}>{w.lat.toFixed(4)}, {w.lng.toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  page: { display: "flex", flexDirection: "column", height: "100vh", overflow: "hidden" },
  header: { background: "#1a1a2e", color: "#fff", padding: "10px 24px", display: "flex", alignItems: "center", gap: 8, flexShrink: 0 },
  logo: { fontWeight: 700, fontSize: 18, marginRight: 16 },
  nav: { display: "flex", gap: 4 },
  navBtn: { padding: "7px 18px", border: "none", background: "transparent", color: "#aaa", cursor: "pointer", borderRadius: 6, fontSize: 14 },
  navActive: { background: "#ffffff18", color: "#fff" },
  logoutBtn: { marginLeft: "auto", padding: "6px 14px", background: "transparent", color: "#aaa", border: "1px solid #444", borderRadius: 6, cursor: "pointer" },
  mapLayout: { display: "flex", flex: 1, overflow: "hidden" },
  controlPanel: { width: 300, background: "#fff", padding: 20, overflowY: "auto", borderRight: "1px solid #e8e8e8" },
  panelTitle: { fontSize: 16, fontWeight: 700, marginBottom: 4 },
  panelSub: { color: "#888", fontSize: 13, marginBottom: 16 },
  label: { display: "block", fontSize: 13, fontWeight: 600, marginBottom: 6, color: "#444" },
  select: { width: "100%", padding: "8px 12px", border: "1.5px solid #e0e0e0", borderRadius: 8, fontSize: 14, marginBottom: 14 },
  optimizeBtn: { width: "100%", padding: "12px", background: "#4a6cf7", color: "#fff", border: "none", borderRadius: 8, fontSize: 14, cursor: "pointer", fontWeight: 600 },
  resultBox: { marginTop: 14, padding: 12, background: "#f0f4ff", borderRadius: 8, fontSize: 14, display: "flex", flexDirection: "column", gap: 4 },
  courierRow: { display: "flex", alignItems: "center", gap: 10, padding: "8px 0", borderBottom: "1px solid #f0f0f0" },
  colorDot: { width: 12, height: 12, borderRadius: "50%", flexShrink: 0 },
  courierName: { fontSize: 14, fontWeight: 500 },
  courierMeta: { fontSize: 12, color: "#888" },
  tableWrap: { flex: 1, overflowY: "auto", padding: 32 },
  tableTitle: { fontSize: 22, fontWeight: 700, marginBottom: 20 },
  table: { width: "100%", borderCollapse: "collapse", background: "#fff", borderRadius: 12, overflow: "hidden", boxShadow: "0 2px 12px rgba(0,0,0,0.08)" },
  th: { padding: "12px 16px", background: "#1a1a2e", color: "#fff", textAlign: "left", fontSize: 13, fontWeight: 600 },
  td: { padding: "12px 16px", borderBottom: "1px solid #f0f0f0", fontSize: 14 },
  badge: { padding: "3px 10px", borderRadius: 99, color: "#fff", fontSize: 12, fontWeight: 600 },
};
