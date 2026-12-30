import { Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "../contexts/AuthContext.jsx";
import AppShell from "../components/layout/AppShell.jsx";
import LandingPage from "../pages/LandingPage.jsx";
import LoginPage from "../pages/LoginPage.jsx";
import DashboardPage from "../pages/DashboardPage.jsx";
import NeedsPage from "../pages/NeedsPage.jsx";
import StockPage from "../pages/StockPage.jsx";
import MatchesPage from "../pages/MatchesPage.jsx";
import MapPage from "../pages/MapPage.jsx";
import DocsPage from "../pages/DocsPage.jsx";
import NotFoundPage from "../pages/NotFoundPage.jsx";
import RegisterPage from "../pages/RegisterPage.jsx";
import AccountsPage from "../pages/AccountsPage.jsx";
import NeedDetailPage from "../pages/NeedDetailPage.jsx";
import MyActivityPage from "../pages/MyActivityPage.jsx";

export default function AppRoutes() {
  return (
    <AuthProvider>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/docs" element={<DocsPage />} />
          <Route element={<AppShell />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/needs" element={<NeedsPage />} />
            <Route path="/needs/:id" element={<NeedDetailPage />} />
            <Route path="/stock" element={<StockPage />} />
            <Route path="/matches" element={<MatchesPage />} />
            <Route path="/map" element={<MapPage />} />
            <Route path="/activity" element={<MyActivityPage />} />
            <Route path="/accounts" element={<AccountsPage />} />
          </Route>
          <Route path="/home" element={<Navigate to="/" replace />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
    </AuthProvider>
  );
}
