import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { authApi } from "../api";
import { useAuthStore } from "../store/authStore";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const setAuth = useAuthStore((s) => s.setAuth);
  const navigate = useNavigate();

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const { data } = await authApi.login(email, password);
      setAuth(data.user, data.access_token);
      if (data.user.role === "admin") navigate("/admin");
      else if (data.user.role === "courier") navigate("/courier");
      else navigate("/catalog");
    } catch {
      setError("Неверный email или пароль");
    }
  };

  return (
    <div style={styles.page}>
      <div style={styles.card}>
        <h1 style={styles.title}>Courier</h1>
        <p style={styles.sub}>Система оптимизации доставки</p>
        <form onSubmit={submit} style={styles.form}>
          <input
            style={styles.input}
            type="email"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <input
            style={styles.input}
            type="password"
            placeholder="Пароль"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
          {error && <p style={styles.error}>{error}</p>}
          <button style={styles.btn} type="submit">Войти</button>
        </form>
        <div style={styles.hints}>
          <b>Тестовые аккаунты:</b>
          <div>admin@courier.ru / admin123</div>
          <div>courier1@courier.ru / courier123</div>
          <div>user1@courier.ru / user123</div>
        </div>
      </div>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  page: { minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "#1a1a2e" },
  card: { background: "#fff", borderRadius: 12, padding: "40px 48px", width: 380, boxShadow: "0 20px 60px rgba(0,0,0,0.3)" },
  title: { textAlign: "center", fontSize: 32, fontWeight: 700, color: "#1a1a2e", marginBottom: 4 },
  sub: { textAlign: "center", color: "#888", marginBottom: 28, fontSize: 14 },
  form: { display: "flex", flexDirection: "column", gap: 14 },
  input: { padding: "12px 16px", border: "1.5px solid #e0e0e0", borderRadius: 8, fontSize: 15, outline: "none" },
  btn: { padding: "14px", background: "#1a1a2e", color: "#fff", border: "none", borderRadius: 8, fontSize: 16, cursor: "pointer", fontWeight: 600, marginTop: 4 },
  error: { color: "#e53e3e", fontSize: 14, textAlign: "center" },
  hints: { marginTop: 24, padding: 14, background: "#f7f7f7", borderRadius: 8, fontSize: 13, color: "#555", lineHeight: 1.8 },
};
