import { useEffect, useState } from "react";
import { MapContainer, TileLayer, Marker, Polyline, Popup } from "react-leaflet";
import L from "leaflet";
import { useNavigate } from "react-router-dom";
import { routesApi, ordersApi } from "../api";
import { CourierRoute, Order } from "../types";
import { useAuthStore } from "../store/authStore";

delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
});

const deliveredIcon = new L.Icon({
  iconUrl: "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-green.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41], iconAnchor: [12, 41],
});

const pendingIcon = new L.Icon({
  iconUrl: "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-blue.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41], iconAnchor: [12, 41],
});

export default function CourierPage() {
  const [route, setRoute] = useState<CourierRoute | null>(null);
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();
  const today = new Date().toISOString().slice(0, 10);

  useEffect(() => {
    Promise.all([
      routesApi.list(today),
      ordersApi.list(),
    ]).then(([routesRes, ordersRes]) => {
      setRoute(routesRes.data[0] || null);
      setOrders(ordersRes.data);
    }).finally(() => setLoading(false));
  }, []);

  const markDelivered = async (orderId: number) => {
    await ordersApi.updateStatus(orderId, "delivered");
    setOrders((prev) => prev.map((o) => o.id === orderId ? { ...o, status: "delivered" } : o));
  };

  const markInTransit = async (orderId: number) => {
    await ordersApi.updateStatus(orderId, "in_transit");
    setOrders((prev) => prev.map((o) => o.id === orderId ? { ...o, status: "in_transit" } : o));
  };

  const ordersMap = new Map(orders.map((o) => [o.id, o]));
  const routeOrders = route
    ? route.ordered_stop_ids.map((id) => ordersMap.get(id)).filter(Boolean) as Order[]
    : orders;

  const statusColor = (status: string) =>
    ({ delivered: "#38a169", in_transit: "#d69e2e", processing: "#4a6cf7" }[status] || "#888");

  const statusLabel = (status: string) =>
    ({ delivered: "Доставлен", in_transit: "В пути", processing: "Назначен" }[status] || status);

  const delivered = routeOrders.filter((o) => o.status === "delivered").length;

  return (
    <div style={styles.page}>
      <header style={styles.header}>
        <span style={styles.logo}>Courier</span>
        <span style={styles.name}>Курьер: {user?.name}</span>
        <div style={styles.stats}>
          {delivered}/{routeOrders.length} доставлено
          {route && <span style={styles.dist}> · {route.total_distance_km.toFixed(1)} км · ~{Math.round(route.estimated_duration_min)} мин</span>}
        </div>
        <button style={styles.logoutBtn} onClick={() => { logout(); navigate("/login"); }}>Выйти</button>
      </header>

      <div style={styles.body}>
        {/* Карта */}
        <div style={styles.mapWrap}>
          <MapContainer center={[55.751244, 37.618423]} zoom={11} style={{ width: "100%", height: "100%" }}>
            <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
            {route && route.polyline.length > 1 && (
              <Polyline positions={route.polyline} color="#4a6cf7" weight={3} dashArray="6,4" />
            )}
            {routeOrders.map((o, idx) => (
              <Marker
                key={o.id}
                position={[o.delivery_lat, o.delivery_lng]}
                icon={o.status === "delivered" ? deliveredIcon : pendingIcon}
              >
                <Popup>
                  <b>#{idx + 1} {o.delivery_address}</b><br />
                  Статус: {statusLabel(o.status)}<br />
                  {o.status !== "delivered" && (
                    <>
                      {o.status === "processing" && (
                        <button onClick={() => markInTransit(o.id)} style={{ marginTop: 8, padding: "4px 10px", cursor: "pointer" }}>
                          Выехал
                        </button>
                      )}
                      <button onClick={() => markDelivered(o.id)} style={{ marginTop: 4, padding: "4px 10px", cursor: "pointer", marginLeft: 6 }}>
                        Доставил
                      </button>
                    </>
                  )}
                </Popup>
              </Marker>
            ))}
          </MapContainer>
        </div>

        {/* Список остановок */}
        <div style={styles.sidebar}>
          <h3 style={styles.sideTitle}>Маршрут на {today}</h3>
          {loading && <p style={{ color: "#888" }}>Загрузка...</p>}
          {!loading && routeOrders.length === 0 && <p style={{ color: "#888" }}>Нет заказов на сегодня</p>}
          {routeOrders.map((o, idx) => (
            <div key={o.id} style={styles.stopCard}>
              <div style={styles.stopNum}>{idx + 1}</div>
              <div style={{ flex: 1 }}>
                <div style={styles.stopAddr}>{o.delivery_address}</div>
                <div style={styles.stopStatus}>
                  <span style={{ ...styles.statusDot, background: statusColor(o.status) }} />
                  {statusLabel(o.status)}
                </div>
              </div>
              {o.status !== "delivered" && (
                <div style={styles.stopActions}>
                  {o.status === "processing" && (
                    <button style={{ ...styles.actionBtn, background: "#d69e2e" }} onClick={() => markInTransit(o.id)}>
                      В путь
                    </button>
                  )}
                  <button style={{ ...styles.actionBtn, background: "#38a169" }} onClick={() => markDelivered(o.id)}>
                    Доставил
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  page: { display: "flex", flexDirection: "column", height: "100vh", background: "#f5f5f5" },
  header: { background: "#1a1a2e", color: "#fff", padding: "12px 24px", display: "flex", alignItems: "center", gap: 16, flexShrink: 0 },
  logo: { fontWeight: 700, fontSize: 20 },
  name: { color: "#aaa", fontSize: 14 },
  stats: { marginLeft: "auto", color: "#7ec8e3", fontSize: 14, fontWeight: 600 },
  dist: { color: "#aaa", fontWeight: 400 },
  logoutBtn: { padding: "6px 14px", background: "transparent", color: "#aaa", border: "1px solid #444", borderRadius: 6, cursor: "pointer" },
  body: { display: "flex", flex: 1, overflow: "hidden" },
  mapWrap: { flex: 1 },
  sidebar: { width: 340, background: "#fff", overflowY: "auto", padding: 16, borderLeft: "1px solid #e8e8e8" },
  sideTitle: { fontSize: 16, fontWeight: 700, marginBottom: 12, color: "#1a1a2e" },
  stopCard: { display: "flex", alignItems: "flex-start", gap: 10, padding: "12px 0", borderBottom: "1px solid #f0f0f0" },
  stopNum: { width: 28, height: 28, borderRadius: "50%", background: "#1a1a2e", color: "#fff", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 700, fontSize: 13, flexShrink: 0 },
  stopAddr: { fontSize: 14, fontWeight: 500, marginBottom: 4 },
  stopStatus: { display: "flex", alignItems: "center", gap: 6, fontSize: 13, color: "#666" },
  statusDot: { width: 8, height: 8, borderRadius: "50%", display: "inline-block" },
  stopActions: { display: "flex", flexDirection: "column", gap: 4, flexShrink: 0 },
  actionBtn: { padding: "5px 10px", border: "none", borderRadius: 6, color: "#fff", cursor: "pointer", fontSize: 12, fontWeight: 600 },
};
