import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth/AuthContext";
import { AuthProvider } from "./auth/AuthContext";
import { ProtectedRoute } from "./auth/ProtectedRoute";
import { Layout } from "./components/Layout";
import { FicheShell } from "./components/fiche/FicheShell";
import { AppShell } from "./components/shell/AppShell";
import { ComingSoon } from "./pages/ComingSoon";
import { Home } from "./pages/Home";
import { About, Privacy, Terms } from "./pages/Info";
import { Login } from "./pages/Login";
import { MapPage } from "./pages/MapPage";
import { Profile } from "./pages/Profile";
import { Dashboard } from "./pages/Dashboard";
import { Interventions } from "./pages/Interventions";
import { Recommendations } from "./pages/Recommendations";
import { Register } from "./pages/Register";
import { RiskAnalysis } from "./pages/RiskAnalysis";
import { Segments } from "./pages/Segments";
import { Import } from "./pages/Import";
import { Parameters } from "./pages/Parameters";
import { Users } from "./pages/Users";
import { MyReports } from "./pages/MyReports";
import { Reports } from "./pages/Reports";
import { SegmentDetail } from "./pages/SegmentDetail";

/** Information pages open to everyone: the frame depends on whether someone is logged in. */
function AdaptiveLayout() {
  const { user, loading } = useAuth();
  if (loading) return null;
  return user ? <AppShell /> : <Layout />;
}

/** Application shell. Add each new page here, wrapped in the ProtectedRoute frame. */
export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="accueil" element={<Home />} />
          <Route element={<Layout />}>
            <Route path="login" element={<Login />} />
            <Route path="register" element={<Register />} />
          </Route>
          <Route element={<AdaptiveLayout />}>
            <Route path="a-propos" element={<About />} />
            <Route path="conditions" element={<Terms />} />
            <Route path="confidentialite" element={<Privacy />} />
            <Route path="bientot/:slug" element={<ComingSoon />} />
          </Route>
          <Route
            element={
              <ProtectedRoute>
                <AppShell />
              </ProtectedRoute>
            }
          >
            <Route index element={<MapPage />} />
            <Route path="profile" element={<Profile />} />
            <Route path="recommandations" element={<Recommendations />} />
          <Route path="interventions" element={<Interventions />} />
          <Route path="tableau-de-bord" element={<Dashboard />} />
            <Route path="utilisateurs" element={<Users />} />
            <Route path="parametres" element={<Parameters />} />
            <Route path="import" element={<Import />} />
            <Route path="segments" element={<Segments />} />
            <Route path="analyse-des-risques" element={<RiskAnalysis />} />
            <Route path="signalements" element={<Reports />} />
            <Route path="signalements/mes" element={<MyReports />} />
          </Route>
          <Route
            element={
              <ProtectedRoute>
                <FicheShell />
              </ProtectedRoute>
            }
          >
            <Route path="segments/:id" element={<SegmentDetail />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
