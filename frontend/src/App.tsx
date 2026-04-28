import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { useEffect } from "react";
import { useAuthStore } from "./store/authStore";
import { usersApi } from "./api";

import LoginPage from "./pages/LoginPage";
import CatalogPage from "./pages/CatalogPage";
import CartPage from "./pages/CartPage";
import OrdersPage from "./pages/OrdersPage";
import CourierPage from "./pages/CourierPage";
import AdminPage from "./pages/AdminPage";

function RequireAuth({ children, roles }: { children: JSX.Element; roles?: string[] }) {
  const { user, token } = useAuthStore();
  if (!token) return <Navigate to="/login" replace />;
  if (roles && user && !roles.includes(user.role)) {
    if (user.role === "admin") return <Navigate to="/admin" replace />;
    if (user.role === "courier") return <Navigate to="/courier" replace />;
    return <Navigate to="/catalog" replace />;
  }
  return children;
}

export default function App() {
  const { token, setAuth, user } = useAuthStore();

  // восстанавливаем пользователя из токена при перезагрузке
  useEffect(() => {
    if (token && !user) {
      usersApi.me().then((r) => setAuth(r.data, token)).catch(() => {});
    }
  }, []);

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/catalog" element={<RequireAuth roles={["user"]}><CatalogPage /></RequireAuth>} />
        <Route path="/cart" element={<RequireAuth roles={["user"]}><CartPage /></RequireAuth>} />
        <Route path="/orders" element={<RequireAuth roles={["user"]}><OrdersPage /></RequireAuth>} />
        <Route path="/courier" element={<RequireAuth roles={["courier"]}><CourierPage /></RequireAuth>} />
        <Route path="/admin" element={<RequireAuth roles={["admin"]}><AdminPage /></RequireAuth>} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
