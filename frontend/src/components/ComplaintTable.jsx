import { useNavigate } from "react-router-dom";
import StatusBadge from "./StatusBadge";
import UrgencyBadge from "./UrgencyBadge";

export default function ComplaintTable({ complaints, showBlock = true, showStaff = true }) {
  const navigate = useNavigate();

  if (!complaints || complaints.length === 0) {
    return (
      <div className="empty-state card">
        <h4>No complaints match the current view</h4>
        <p>Try clearing filters or submitting a new maintenance report.</p>
      </div>
    );
  }

  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            <th>Reference</th>
            <th>Complaint</th>
            {showBlock && <th>Block / Unit</th>}
            <th>AI Category</th>
            <th>Urgency</th>
            <th>Status</th>
            {showStaff && <th>Assigned To</th>}
            <th>Created</th>
          </tr>
        </thead>
        <tbody>
          {complaints.map((c) => (
            <tr
              key={c.id}
              className="table-link-row"
              onClick={() => navigate(`/complaints/${c.id}`)}
            >
              <td>
                <span className="mono" style={{ fontWeight: 600, fontSize: 12.5, color: "var(--accent-slate)" }}>
                  {c.reference_code}
                </span>
                <div style={{ display: "flex", gap: 4, flexWrap: "wrap", marginTop: 3 }}>
                  {c.needs_manager_review && <span className="badge badge-warning">Review</span>}
                  {c.is_disputed && <span className="badge badge-dispute">Disputed</span>}
                  {c.is_sla_overdue && <span className="badge badge-urgency-critical">&gt;3d SLA</span>}
                </div>
              </td>
              <td style={{ maxWidth: 290 }}>
                <div style={{ fontWeight: 600, color: "var(--text-primary)" }}>{c.title}</div>
                <div
                  style={{
                    fontSize: 12,
                    color: "var(--text-muted)",
                    whiteSpace: "nowrap",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    maxWidth: 270,
                  }}
                >
                  {c.description}
                </div>
              </td>
              {showBlock && (
                <td>
                  <div style={{ fontWeight: 500 }}>{c.block_code}</div>
                  <div className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                    Unit {c.unit_number}
                  </div>
                </td>
              )}
              <td>
                <span className="badge badge-category">{c.final_category}</span>
                <div className="mono" style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 3 }}>
                  {(c.ml_confidence * 100).toFixed(0)}% conf
                </div>
              </td>
              <td>
                <UrgencyBadge urgency={c.urgency} />
              </td>
              <td>
                <StatusBadge status={c.status} />
              </td>
              {showStaff && (
                <td>
                  {c.assigned_staff_name ? (
                    <span style={{ fontWeight: 500 }}>{c.assigned_staff_name}</span>
                  ) : (
                    <span style={{ color: "var(--text-muted)", fontSize: 12.5 }}>Unassigned</span>
                  )}
                </td>
              )}
              <td>
                <span className="mono" style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                  {new Date(c.created_at).toLocaleDateString()}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
