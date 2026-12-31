import { useEffect, useRef, useState } from "react";
import { Link, Navigate, NavLink, Outlet, useNavigate } from "react-router-dom";
import Brand from "../Brand.jsx";
import { useAuth } from "../../contexts/AuthContext.jsx";
import { apiGet } from "../../lib/apiClient.js";

export default function AppShell() {
  const { user, status, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [unread, setUnread] = useState(0);
  const menuRef = useRef(null);

  useEffect(() => {
    function close(event) { if (!menuRef.current?.contains(event.target)) setMenuOpen(false); }
    function escape(event) { if (event.key === "Escape") setMenuOpen(false); }
    document.addEventListener("pointerdown", close);
    document.addEventListener("keydown", escape);
    return () => { document.removeEventListener("pointerdown", close); document.removeEventListener("keydown", escape); };
  }, []);

  useEffect(() => {
    if (!user) return undefined;
    let active = true;
    const refresh = () => apiGet("/notifications/").then((rows) => {
      if (active) setUnread(rows.filter((row) => !row.is_read).length);
    }).catch(() => {});
    refresh();
    const id = setInterval(refresh, 20000);
    return () => { active = false; clearInterval(id); };
  }, [user?.id]);

  if (status === "loading") return <main className="page-loading">Loading your workspace...</main>;
  if (!user) return <Navigate to="/login" replace />;

  const name = user.organization_name || user.first_name || user.email?.split("@")[0] || "ReliefMatch user";
  const initials = name.split(/[\s._-]+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join("").toUpperCase() || "R";
  const navItems = [
    ["/overview", "Overview"], ["/dashboard", "Community"], ["/needs", "Requests"], ["/map", "Map"],
    ...(user.role === "ngo" || user.role === "admin" ? [["/stock", "Inventory"], ["/matches", "Matches"]] : []),
    ...(user.role !== "user" ? [["/tasks", "Operations"]] : []), ["/assistant", "Assistant"],
    ...(user.role === "admin" ? [["/accounts", "Accounts"]] : []),
  ];

  return <div className="app-frame">
    <header className="workspace-header">
      <span className="workspace-brand"><Brand to="/overview" /></span>
      <nav className="primary-tabs" aria-label="Workspace navigation">
        {navItems.map(([to, label]) => <NavLink key={to} to={to} className={({ isActive }) => `primary-tab${isActive ? " active" : ""}`}>{label}</NavLink>)}
      </nav>
      <div className="profile-menu-wrap" ref={menuRef}>
        <Link to="/notifications" className="notification-bell" aria-label={`Notifications${unread ? `, ${unread} unread` : ""}`}>
          <svg className="notification-bell-icon" aria-hidden="true" viewBox="0 0 24 24"><path d="M18 9a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4" /></svg><span className="notification-bell-label">Notifications</span>
          {unread > 0 && <span className="notification-count">{unread > 99 ? "99+" : unread}</span>}
        </Link>
        <button className="profile-avatar" type="button" aria-label="Open account menu" aria-expanded={menuOpen} onClick={() => setMenuOpen((open) => !open)}>{initials}<span className="avatar-chevron" aria-hidden="true">⌄</span></button>
        {menuOpen && <div className="profile-menu" role="menu">
          <div className="profile-menu-heading"><strong>{name}</strong><small>{user.email} · {user.role}</small></div>
          <Link role="menuitem" to="/notifications" onClick={() => setMenuOpen(false)}>Notifications{unread > 0 ? ` · ${unread} unread` : ""}</Link>
          <Link role="menuitem" to="/activity" onClick={() => setMenuOpen(false)}>My activity</Link>
          <Link role="menuitem" to="/docs" onClick={() => setMenuOpen(false)}>About ReliefMatch</Link>
          <button role="menuitem" type="button" onClick={() => { logout(); navigate("/login"); }}>Sign out</button>
        </div>}
      </div>
    </header>
    <main className="page-content"><Outlet /></main>
  </div>;
}
