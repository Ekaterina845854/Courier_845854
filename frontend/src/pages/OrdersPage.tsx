import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ordersApi } from "../api";
import { Order } from "../types";
import { useAuthStore } from "../store/authStore";

const STATUS_LABELS: Record<string, string> = {
  pending: "Ожидает", processing: "В обработке", in_transit: "В пути",
  delivered: "Доставлен", cancelled: "Отменён",
};
const STATUS_COLORS: Record<string, string> = {
  pending: "#888", processing: "#4a6cf7", in_transit: "#d69e2e",
  delivered: "#38a169", cancelled: "#e53e3e",
};

export default function OrdersPage() {
  const [orders, setOrders] = useState<Order[]>([]);
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();

  useEffect(() => {
    ordersApi.list().then((r) => setOrders(r.data));
  }, []);

  return (
    <div style={styles.page}>
      <header style={styles.header}>
        <button style={styles.back} onClick={() => navigate("/catalog")}>← Каталог</button>
        <span style={styles.title}>Мои заказы</span>
        <button style={styles.logoutBtn} onClick={() => { logout(); navigate("/login"); }}>Выйти</button>
      </header>
      <div style={styles.list}>
        {orders.length === 0 && <p style={{ color: "#888", padding: 32 }}>Заказов пока нет</p>}
        {orders.map((o) => (
          <div key={o.id} style={styles.card}>
            <div style={styles.cardHeader}>
              <span style={styles.orderId}>Заказ #{o.id}</span>
              <span style={{ ...styles.status, background: STATUS_COLORS[o.status] }}>
                {STATUS_LABELS[o.status]}
              </span>
            </div>
            <div style={styles.address}>{o.delivery_address}</div>
            <div style={styles.meta}>
              {o.items.length} товар(а) · {new Date(o.created_at).toLocaleDateString("ru-RU")}
              {o.courier_id && ` · Курьер назначен`}
            </div>
            <div style={styles.items}>
              {o.items.map((item, i) => (
                <span key={i} style={styles.item}>
                  Товар #{item.product_id} × {item.quantity}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  page: { minHeight: "100vh", background: "#f5f5f5" },
  header: { background: "#1a1a2e", color: "#fff", padding: "14px 32px", display: "flex", alignItems: "center", gap: 16 },
  back: { background: "none", border: "none", color: "#7ec8e3", cursor: "pointer", fontSize: 15 },
  title: { fontWeight: 700, fontSize: 20 },
  logoutBtn: { marginLeft: "auto", padding: "6px 14px", background: "transparent", color: "#aaa", border: "1px solid #444", borderRadius: 6, cursor: "pointer" },
  list: { maxWidth: 680, margin: "0 auto", padding: "24px 16px", display: "flex", flexDirection: "column", gap: 16 },
  card: { background: "#fff", borderRadius: 12, padding: "20px 24px", boxShadow: "0 2px 8px rgba(0,0,0,0.06)" },
  cardHeader: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 },
  orderId: { fontWeight: 700, fontSize: 16, color: "#1a1a2e" },
  status: { padding: "3px 12px", borderRadius: 99, color: "#fff", fontSize: 12, fontWeight: 600 },
  address: { fontSize: 14, color: "#444", marginBottom: 6 },
  meta: { fontSize: 13, color: "#888", marginBottom: 10 },
  items: { display: "flex", gap: 8, flexWrap: "wrap" },
  item: { padding: "3px 10px", background: "#f0f0f0", borderRadius: 99, fontSize: 12, color: "#555" },
};
