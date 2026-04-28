import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { productsApi } from "../api";
import { Product } from "../types";
import { useCartStore } from "../store/cartStore";
import { useAuthStore } from "../store/authStore";

const CATEGORIES = ["Все", "Электроника", "Мебель", "Бытовая техника", "Одежда", "Книги", "Инструменты", "Спорт"];

export default function CatalogPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [category, setCategory] = useState("Все");
  const { add, items } = useCartStore();
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();

  useEffect(() => {
    productsApi.list().then((r) => setProducts(r.data));
  }, []);

  const filtered = category === "Все" ? products : products.filter((p) => p.category === category);
  const cartCount = items.reduce((s, i) => s + i.quantity, 0);

  return (
    <div style={styles.page}>
      <header style={styles.header}>
        <span style={styles.logo}>Courier</span>
        <span style={styles.greeting}>Привет, {user?.name}</span>
        <div style={styles.headerRight}>
          <button style={styles.cartBtn} onClick={() => navigate("/cart")}>
            Корзина {cartCount > 0 && <span style={styles.badge}>{cartCount}</span>}
          </button>
          <button style={styles.logoutBtn} onClick={() => { logout(); navigate("/login"); }}>Выйти</button>
        </div>
      </header>

      <div style={styles.cats}>
        {CATEGORIES.map((c) => (
          <button
            key={c}
            style={{ ...styles.catBtn, ...(category === c ? styles.catActive : {}) }}
            onClick={() => setCategory(c)}
          >
            {c}
          </button>
        ))}
      </div>

      <div style={styles.grid}>
        {filtered.map((p) => (
          <div key={p.id} style={styles.card}>
            <div style={styles.imgBox}>
              {p.image_url ? (
                <img src={p.image_url} alt={p.name} style={styles.img} />
              ) : (
                <div style={styles.imgPlaceholder}>{p.category[0]}</div>
              )}
            </div>
            <div style={styles.cardBody}>
              <span style={styles.cardCat}>{p.category}</span>
              <h3 style={styles.cardName}>{p.name}</h3>
              <p style={styles.cardDesc}>{p.description || ""}</p>
              <div style={styles.cardFooter}>
                <span style={styles.price}>{Number(p.price).toLocaleString("ru-RU")} ₽</span>
                <button style={styles.addBtn} onClick={() => add(p)}>В корзину</button>
              </div>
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
  logo: { fontWeight: 700, fontSize: 22 },
  greeting: { marginLeft: 16, color: "#aaa", fontSize: 14 },
  headerRight: { marginLeft: "auto", display: "flex", gap: 12 },
  cartBtn: { padding: "8px 20px", background: "#4a6cf7", color: "#fff", border: "none", borderRadius: 8, cursor: "pointer", fontWeight: 600, position: "relative" },
  logoutBtn: { padding: "8px 16px", background: "transparent", color: "#aaa", border: "1px solid #444", borderRadius: 8, cursor: "pointer" },
  badge: { background: "#ff4757", color: "#fff", borderRadius: 99, padding: "1px 7px", fontSize: 12, marginLeft: 6 },
  cats: { padding: "20px 32px 0", display: "flex", gap: 10, flexWrap: "wrap" },
  catBtn: { padding: "7px 18px", border: "1.5px solid #ddd", borderRadius: 99, background: "#fff", cursor: "pointer", fontSize: 14 },
  catActive: { background: "#1a1a2e", color: "#fff", borderColor: "#1a1a2e" },
  grid: { display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))", gap: 20, padding: 32 },
  card: { background: "#fff", borderRadius: 12, overflow: "hidden", boxShadow: "0 2px 12px rgba(0,0,0,0.08)", display: "flex", flexDirection: "column" },
  imgBox: { height: 160, background: "#f0f0f0", display: "flex", alignItems: "center", justifyContent: "center" },
  img: { width: "100%", height: "100%", objectFit: "cover" },
  imgPlaceholder: { fontSize: 64, color: "#ccc" },
  cardBody: { padding: "16px 20px", display: "flex", flexDirection: "column", gap: 6, flex: 1 },
  cardCat: { fontSize: 12, color: "#888", textTransform: "uppercase", letterSpacing: 1 },
  cardName: { fontSize: 16, fontWeight: 600, color: "#1a1a2e" },
  cardDesc: { fontSize: 13, color: "#666", flex: 1 },
  cardFooter: { display: "flex", alignItems: "center", justifyContent: "space-between", marginTop: 12 },
  price: { fontSize: 18, fontWeight: 700, color: "#1a1a2e" },
  addBtn: { padding: "8px 16px", background: "#4a6cf7", color: "#fff", border: "none", borderRadius: 8, cursor: "pointer", fontSize: 13, fontWeight: 600 },
};
