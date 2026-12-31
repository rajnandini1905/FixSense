import { useEffect, useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";
import { Icons } from "./Icons";
import NotificationDrawer from "./NotificationDrawer";

export default function Layout({ title, subtitle, actions, children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [unread, setUnread] = useState(0);
  const [installPrompt, setInstallPrompt] = useState(null);

  useEffect(() => {
    api.unreadCount().then((r) => setUnread(r.unread_count || 0)).catch(() => {});
    const handler = (e) => {
      e.preventDefault();
      setInstallPrompt(e);
    };
    window.addEventListener("beforeinstallprompt", handler);
    return () => window.removeEventListener("beforeinstallprompt", handler);
  }, []);

  const handleInstall = async () => {
    if (!installPrompt) return;
    installPrompt.prompt();
    await installPrompt.userChoice;
    setInstallPrompt(null);
  };

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const initials = (user?.full_name || "FS")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  const navItems =
    user?.role === "manager"
      ? [
          { to: "/manager", label: "Command Center", icon: <Icons.Dashboard />, end: true },
          { to: "/manager/complaints", label: "All Complaints", icon: <Icons.Ticket /> },
          { to: "/manager/intelligence", label: "AI & Recurring Lab", icon: <Icons.Brain /> },
          { to: "/manager/people", label: "Blocks & People", icon: <Icons.Users /> },
        ]
      : user?.role === "resident"
      ? [
          { to: "/resident", label: "My Dashboard", icon: <Icons.Dashboard />, end: true },
          { to: "/resident/new", label: "Submit Complaint", icon: <Icons.Plus /> },
        ]
      : [{ to: "/staff", label: "My Work Queue", icon: <Icons.Wrench />, end: true }];

  return (
    <div className="app-shell">
      <div
        className={`sidebar-backdrop ${sidebarOpen ? "open" : ""}`}
        onClick={() => setSidebarOpen(false)}
      />

      <aside className={`sidebar blueprint-grid ${sidebarOpen ? "open" : ""}`}>
        <div className="sidebar-brand">
          <div className="brand-mark">
            <Icons.Logo size={22} />
          </div>
          <div>
            <div className="brand-name">FixSense</div>
            <div className="brand-tag">Complaint AI</div>
          </div>
        </div>

        <nav className="sidebar-nav">
          <div className="nav-section-label">Workspace</div>
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
              onClick={() => setSidebarOpen(false)}
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}

          {installPrompt && (
            <>
              <div className="nav-section-label" style={{ marginTop: 18 }}>
                App
              </div>
              <button
                className="nav-link"
                style={{ width: "100%", border: "none", background: "transparent", cursor: "pointer" }}
                onClick={handleInstall}
              >
                <Icons.Download />
                <span>Install FixSense</span>
              </button>
            </>
          )}
        </nav>

        <div className="sidebar-footer">
          <div className="user-chip">
            <div className="avatar">{initials}</div>
            <div className="user-meta">
              <div className="user-name">{user?.full_name}</div>
              <div className="user-role">
                {user?.role}
                {user?.unit_number ? ` · ${user.unit_number}` : ""}
                {user?.employee_code ? ` · ${user.employee_code}` : ""}
              </div>
            </div>
            <button
              className="btn btn-ghost btn-icon"
              style={{ color: "#98A2AA" }}
              onClick={handleLogout}
              title="Sign out"
              aria-label="Sign out"
            >
              <Icons.Logout size={17} />
            </button>
          </div>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="btn btn-secondary btn-icon mobile-menu-btn"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <Icons.Menu />
            </button>
            <div>
              <h1 className="topbar-title">{title}</h1>
              {subtitle && <div className="topbar-subtitle">{subtitle}</div>}
            </div>
          </div>

          <div className="topbar-actions">
            {actions}
            <button
              className="btn btn-secondary btn-icon notif-btn"
              onClick={() => setNotifOpen(true)}
              aria-label="Notifications"
            >
              <Icons.Bell size={18} />
              {unread > 0 && <span className="notif-count">{unread}</span>}
            </button>
          </div>
        </header>

        <main className="page-content">{children}</main>
      </div>

      <NotificationDrawer
        open={notifOpen}
        onClose={() => setNotifOpen(false)}
        onUnreadChange={setUnread}
      />
    </div>
  );
}
