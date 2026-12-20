import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./auth/AuthContext";
import { ProtectedRoute } from "./auth/ProtectedRoute";
import { Layout } from "./components/Layout";
import { About, Privacy, Terms } from "./pages/Info";
import { Login } from "./pages/Login";
import { MapPage } from "./pages/MapPage";
import { Profile } from "./pages/Profile";
import { Register } from "./pages/Register";
import { SegmentDetail } from "./pages/SegmentDetail";

/** Application shell. Add each new page here, wrapped in ProtectedRoute. */
export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route
              index
              element={
                <ProtectedRoute>
                  <MapPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="segments/:id"
              element={
                <ProtectedRoute>
                  <SegmentDetail />
                </ProtectedRoute>
              }
            />
            <Route path="a-propos" element={<About />} />
            <Route path="conditions" element={<Terms />} />
            <Route path="confidentialite" element={<Privacy />} />
            <Route path="login" element={<Login />} />
            <Route path="register" element={<Register />} />
            <Route
              path="profile"
              element={
                <ProtectedRoute>
                  <Profile />
                </ProtectedRoute>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
