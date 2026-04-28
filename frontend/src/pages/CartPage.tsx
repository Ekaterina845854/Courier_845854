import { useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { MapContainer, TileLayer, Marker, useMapEvents } from "react-leaflet";
import L from "leaflet";
import { useCartStore } from "../store/cartStore";
import { ordersApi } from "../api";

// fix leaflet icon
delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
});

function MapClickHandler({ onSelect }: { onSelect: (lat: number, lng: number) => void }) {
  useMapEvents({ click: (e) => onSelect(e.latlng.lat, e.latlng.lng) });
  return null;
}

export default function CartPage() {
  const { items, remove, updateQty, clear, total } = useCartStore();
  const [deliveryLat, setDeliveryLat] = useState<number | null>(null);
  const [deliveryLng, setDeliveryLng] = useState<number | null>(null);
  const [address, setAddress] = useState("");
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const navigate = useNavigate();

  const handleOrder = async () => {
    if (!deliveryLat || !deliveryLng || !address) return;
    setLoading(true);
    try {
      await ordersApi.create({
        delivery_lat: deliveryLat,
        delivery_lng: deliveryLng,
        delivery_address: address,
        items: items.map((i) => ({ product_id: i.product.id, quantity: i.quantity })),
      });
      clear();
      setSuccess(true);
    } finally {
      setLoading(false);
    }
  };

  if (success) {
    return (
      <div style={styles.page}>
        <div style={styles.successCard}>
          <div style={{ fontSize: 64 }}>✅</div>
          <h2>Заказ создан!</h2>
          <p>Ваш заказ передан в обработку. Курьер скоро свяжется с вами.</p>
          <button style={styles.btn} onClick={() => navigate("/catalog")}>Назад в каталог</button>
          <button style={{ ...styles.btn, background: "#666", marginLeft: 12 }} onClick={() => navigate("/orders")}>
            Мои заказы
          </button>
        </div>
      </div>
    );
  }

  return (
    <div style={styles.page}>
      <div style={styles.container}>
        <button style={styles.back} onClick={() => navigate("/catalog")}>← Каталог</button>
        <h2 style={styles.title}>Корзина</h2>

        {items.length === 0 ? (
          <p style={{ color: "#888" }}>Корзина пуста</p>
        ) : (
          <>
            <div style={styles.list}>
              {items.map((i) => (
                <div key={i.product.id} style={styles.item}>
                  <div>
                    <div style={styles.itemName}>{i.product.name}</div>
                    <div style={styles.itemPrice}>{Number(i.product.price).toLocaleString("ru-RU")} ₽</div>
                  </div>
                  <div style={styles.itemQty}>
                    <button style={styles.qtyBtn} onClick={() => updateQty(i.product.id, i.quantity - 1)}>−</button>
                    <span style={styles.qty}>{i.quantity}</span>
                    <button style={styles.qtyBtn} onClick={() => updateQty(i.product.id, i.quantity + 1)}>+</button>
                    <button style={styles.delBtn} onClick={() => remove(i.product.id)}>✕</button>
                  </div>
                </div>
              ))}
            </div>

            <div style={styles.totalRow}>
              <b>Итого:</b>
              <b style={{ fontSize: 22 }}>{total().toLocaleString("ru-RU")} ₽</b>
            </div>

            <h3 style={{ marginTop: 28, marginBottom: 12 }}>Укажите адрес доставки</h3>
            <input
              style={styles.input}
              placeholder="Введите адрес доставки"
              value={address}
              onChange={(e) => setAddress(e.target.value)}
            />
            <p style={{ color: "#888", fontSize: 13, marginBottom: 8 }}>
              Кликните по карте чтобы выбрать точку доставки
            </p>
            <div style={styles.mapWrap}>
              <MapContainer center={[55.751244, 37.618423]} zoom={11} style={{ width: "100%", height: "100%" }}>
                <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
                <MapClickHandler
                  onSelect={(lat, lng) => {
                    setDeliveryLat(lat);
                    setDeliveryLng(lng);
                  }}
                />
                {deliveryLat && deliveryLng && (
                  <Marker position={[deliveryLat, deliveryLng]} />
                )}
              </MapContainer>
            </div>
            {deliveryLat && (
              <p style={styles.coords}>
                Выбрано: {deliveryLat.toFixed(5)}, {deliveryLng!.toFixed(5)}
              </p>
            )}

            <button
              style={{ ...styles.btn, marginTop: 20, opacity: (!deliveryLat || !address || loading) ? 0.5 : 1 }}
              onClick={handleOrder}
              disabled={!deliveryLat || !address || loading}
            >
              {loading ? "Создаём заказ..." : "Оформить заказ"}
            </button>
          </>
        )}
      </div>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  page: { minHeight: "100vh", background: "#f5f5f5", padding: 32 },
  container: { maxWidth: 680, margin: "0 auto", background: "#fff", borderRadius: 12, padding: 32, boxShadow: "0 2px 12px rgba(0,0,0,0.08)" },
  back: { background: "none", border: "none", cursor: "pointer", color: "#4a6cf7", fontSize: 15, marginBottom: 16, padding: 0 },
  title: { fontSize: 26, fontWeight: 700, marginBottom: 20 },
  list: { display: "flex", flexDirection: "column", gap: 12 },
  item: { display: "flex", justifyContent: "space-between", alignItems: "center", padding: "14px 0", borderBottom: "1px solid #f0f0f0" },
  itemName: { fontWeight: 600, fontSize: 15 },
  itemPrice: { color: "#888", fontSize: 14 },
  itemQty: { display: "flex", alignItems: "center", gap: 8 },
  qtyBtn: { width: 28, height: 28, border: "1.5px solid #ddd", borderRadius: 6, cursor: "pointer", background: "#f7f7f7", fontSize: 16 },
  qty: { fontSize: 16, fontWeight: 600, minWidth: 24, textAlign: "center" },
  delBtn: { marginLeft: 8, border: "none", background: "none", cursor: "pointer", color: "#e53e3e", fontSize: 16 },
  totalRow: { display: "flex", justifyContent: "space-between", alignItems: "center", padding: "16px 0", borderTop: "2px solid #f0f0f0", marginTop: 8 },
  input: { width: "100%", padding: "12px 16px", border: "1.5px solid #e0e0e0", borderRadius: 8, fontSize: 15, marginBottom: 12 },
  mapWrap: { height: 340, borderRadius: 10, overflow: "hidden", border: "1.5px solid #e0e0e0" },
  coords: { color: "#4a6cf7", fontSize: 13, marginTop: 8 },
  btn: { padding: "14px 32px", background: "#1a1a2e", color: "#fff", border: "none", borderRadius: 8, fontSize: 16, cursor: "pointer", fontWeight: 600 },
  successCard: { maxWidth: 480, margin: "80px auto", background: "#fff", borderRadius: 12, padding: 48, textAlign: "center", boxShadow: "0 2px 20px rgba(0,0,0,0.1)", display: "flex", flexDirection: "column", gap: 16 },
};
