import { useEffect, useRef, useState } from "react";
import { Link, Navigate, NavLink, Outlet, useNavigate } from "react-router-dom";
import Brand from "../Brand.jsx";
import { useAuth } from "../../contexts/AuthContext.jsx";

export default function AppShell() {
  const { user, status, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef(null);
  useEffect(() => {
    function close(event) { if (!menuRef.current?.contains(event.target)) setMenuOpen(false); }
    function escape(event) { if (event.key === "Escape") setMenuOpen(false); }
    document.addEventListener("pointerdown", close); document.addEventListener("keydown", escape);
    return () => { document.removeEventListener("pointerdown", close); document.removeEventListener("keydown", escape); };
  }, []);
  if (status === "loading") return <main className="page-loading">Loading your workspace…</main>;
  if (!user) return <Navigate to="/login" replace />;
  const name = user.organization_name || user.first_name || user.email?.split("@")[0] || "ReliefMatch user";
  const nameParts = name.trim().split(/[\s._-]+/).filter(Boolean);
  const initials = nameParts.length > 1 ? nameParts.slice(0, 2).map((part) => part[0]).join("").toUpperCase() : (nameParts[0] || "R").slice(0, 2).toUpperCase();
  const menuItems = [{ to: "/activity", label: "My activity", icon: "◷" }, { to: "/needs", label: "Needs", icon: "＋" }, { to: "/stock", label: "Stock", icon: "▤" }, { to: "/matches", label: "Matches", icon: "⇄" }, ...(user.role === "admin" ? [{ to: "/accounts", label: "Accounts", icon: "♙" }] : [])];
  return <div className="app-frame">
    <header className="workspace-header">
      <Link to="/dashboard" className="workspace-brand"><Brand /></Link>
      <nav className="primary-tabs" aria-label="Workspace views">
        <NavLink to="/dashboard" className={({ isActive }) => `primary-tab${isActive ? " active" : ""}`}>Feed</NavLink>
        <NavLink to="/map" className={({ isActive }) => `primary-tab${isActive ? " active" : ""}`}>Map</NavLink>
      </nav>
      <div className="profile-menu-wrap" ref={menuRef}>
        <button className="profile-avatar" type="button" aria-label="Open account menu" aria-expanded={menuOpen} onClick={() => setMenuOpen((open) => !open)}>{initials || "R"}<span className="avatar-chevron">⌄</span></button>
        {menuOpen && <div className="profile-menu" role="menu">
          <div className="profile-menu-heading"><strong>{user.organization_name || user.first_name || "ReliefMatch account"}</strong><small>{user.email} · {user.role}</small></div>
          {menuItems.map((item) => <Link role="menuitem" key={item.to} to={item.to} onClick={() => setMenuOpen(false)}><span>{item.icon}</span>{item.label}</Link>)}
          <button role="menuitem" type="button" onClick={() => { logout(); navigate("/login"); }}><span>↪</span>Sign out</button>
        </div>}
      </div>
    </header>
    <main className="page-content"><Outlet /></main>
  </div>;
}
