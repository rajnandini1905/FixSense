import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api";
import { Icons } from "./Icons";

export default function NotificationDrawer({ open, onClose, onUnreadChange }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const load = async () => {
    setLoading(true);
    try {
      const data = await api.listNotifications();
      setItems(data);
      const unread = data.filter((n) => !n.is_read).length;
      onUnreadChange?.(unread);
    } catch {
      // Ignore silently in drawer
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (open) load();
  }, [open]);

  if (!open) return null;

  const handleReadAll = async () => {
    await api.markAllRead();
    load();
  };

  const handleClick = async (notif) => {
    if (!notif.is_read) {
      await api.markRead(notif.id);
    }
    if (notif.complaint_id) {
      onClose();
      navigate(`/complaints/${notif.complaint_id}`);
    } else {
      load();
    }
  };

  return (
    <div className="overlay drawer-overlay" onClick={onClose}>
      <div className="drawer-box" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-header">
          <div>
            <h3 style={{ fontSize: 17 }}>Notifications</h3>
            <p className="card-subtitle">Status updates, assignments & AI alerts</p>
          </div>
          <div style={{ display: "flex", gap: 6 }}>
            <button className="btn btn-ghost btn-sm" onClick={handleReadAll}>
              Mark all read
            </button>
            <button className="btn btn-ghost btn-icon" onClick={onClose} aria-label="Close">
              <Icons.Close />
            </button>
          </div>
        </div>
        <div className="drawer-body">
          {loading ? (
            <div className="loading-center">
              <div className="spinner" />
            </div>
          ) : items.length === 0 ? (
            <div className="empty-state">
              <Icons.Bell size={28} />
              <h4>You're all caught up</h4>
              <p>New assignments and complaint updates will appear here.</p>
            </div>
          ) : (
            items.map((n) => (
              <div
                key={n.id}
                className={`notif-item ${n.is_read ? "" : "unread"}`}
                onClick={() => handleClick(n)}
              >
                <div style={{ display: "flex", justifyContent: "space-between", gap: 8, marginBottom: 4 }}>
                  <strong style={{ fontSize: 13 }}>{n.title}</strong>
                  <span className="mono" style={{ fontSize: 10.5, color: "var(--text-muted)" }}>
                    {new Date(n.created_at).toLocaleDateString()}
                  </span>
                </div>
                <p style={{ fontSize: 12.5, color: "var(--text-secondary)" }}>{n.message}</p>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
