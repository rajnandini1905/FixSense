import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Icons } from "../components/Icons";
import Layout from "../components/Layout";
import StatusBadge from "../components/StatusBadge";
import UrgencyBadge from "../components/UrgencyBadge";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

const CATEGORIES = [
  "Plumbing",
  "Electrical",
  "Cleaning",
  "HVAC",
  "Security",
  "Structural Maintenance",
  "Appliances",
  "Pest Control",
];

export default function ComplaintDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();

  const [complaint, setComplaint] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");
  const [busy, setBusy] = useState(false);

  const [selectedStaff, setSelectedStaff] = useState("");
  const [assignReason, setAssignReason] = useState("");
  const [overrideCat, setOverrideCat] = useState("");
  const [resolutionNotes, setResolutionNotes] = useState("");
  const [reopenReason, setReopenReason] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.getComplaint(id);
      setComplaint(data);
      setOverrideCat(data.final_category);
      if (data.recommendations?.length) {
        setSelectedStaff(String(data.recommendations[0].staff_id));
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  const act = async (fn, successMsg) => {
    setBusy(true);
    setError("");
    setFeedback("");
    try {
      const updated = await fn();
      setComplaint(updated);
      setFeedback(successMsg);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return (
      <Layout title="Complaint Detail">
        <div className="loading-center">
          <div className="spinner" />
        </div>
      </Layout>
    );
  }

  if (error && !complaint) {
    return (
      <Layout title="Complaint Detail">
        <div className="alert alert-error">{error}</div>
      </Layout>
    );
  }

  const backPath =
    user?.role === "manager" ? "/manager/complaints" : user?.role === "resident" ? "/resident" : "/staff";

  return (
    <Layout
      title={complaint.reference_code}
      subtitle={`${complaint.block_name} · Unit ${complaint.unit_number}`}
      actions={
        <button className="btn btn-secondary btn-sm" onClick={() => navigate(backPath)}>
          <Icons.ArrowLeft /> Back
        </button>
      }
    >
      {error && <div className="alert alert-error" style={{ marginBottom: 16 }}>{error}</div>}
      {feedback && <div className="alert alert-success" style={{ marginBottom: 16 }}>{feedback}</div>}

      <div className="grid-sidebar-right">
        {/* Left column: Issue, ML details, Timeline */}
        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <div className="card">
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12 }}>
              <StatusBadge status={complaint.status} />
              <UrgencyBadge urgency={complaint.urgency} />
              <span className="badge badge-category">{complaint.final_category}</span>
              {complaint.needs_manager_review && <span className="badge badge-warning">Needs ML Review</span>}
              {complaint.is_disputed && <span className="badge badge-dispute">Disputed</span>}
              {complaint.is_sla_overdue && (
                <span className="badge badge-urgency-critical">
                  SLA Overdue ({complaint.days_since_assignment}d)
                </span>
              )}
            </div>

            <h2 style={{ fontSize: 22, marginBottom: 10 }}>{complaint.title}</h2>
            <p style={{ color: "var(--text-secondary)", lineHeight: 1.65, whiteSpace: "pre-wrap" }}>
              {complaint.description}
            </p>

            {complaint.urgency_reasons?.length > 0 && (
              <div className="alert alert-warning" style={{ marginTop: 16 }}>
                <Icons.Alert size={16} />
                <div>
                  <strong>Urgency Engine Signals:</strong> {complaint.urgency_reasons.join(" · ")}
                </div>
              </div>
            )}

            {complaint.dispute_reason && (
              <div className="alert alert-error" style={{ marginTop: 12 }}>
                <Icons.Alert size={16} />
                <div>
                  <strong>Resident Dispute / Reopen Reason:</strong> {complaint.dispute_reason}
                </div>
              </div>
            )}

            {complaint.resolution_notes && (
              <div className="alert alert-success" style={{ marginTop: 12 }}>
                <Icons.Check size={16} />
                <div>
                  <strong>Resolution Notes:</strong> {complaint.resolution_notes}
                </div>
              </div>
            )}
          </div>

          {/* Workflow Timeline */}
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title">Status & Audit Timeline</h3>
                <p className="card-subtitle">Immutable record of every lifecycle event</p>
              </div>
            </div>
            <div className="timeline">
              {complaint.status_history.map((h) => (
                <div className="timeline-item" key={h.id}>
                  <div className="timeline-dot" />
                  <div style={{ fontWeight: 600, fontSize: 13.5 }}>
                    {h.from_status ? `${h.from_status} → ${h.to_status}` : h.to_status}
                  </div>
                  {h.note && (
                    <div style={{ fontSize: 13, color: "var(--text-secondary)", marginTop: 2 }}>
                      {h.note}
                    </div>
                  )}
                  <div className="timeline-meta mono">
                    <span>{h.changed_by_name} ({h.changed_by_role})</span>
                    <span>·</span>
                    <span>{new Date(h.created_at).toLocaleString()}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Right column: Actions, ML Confidence, Assignment */}
        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          {/* Role-Specific Actions */}
          <div className="card">
            <h3 className="card-title" style={{ marginBottom: 12 }}>Actions</h3>

            {/* Staff Actions */}
            {user?.role === "staff" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {complaint.status === "Assigned" && (
                  <button
                    className="btn btn-primary"
                    disabled={busy}
                    onClick={() =>
                      act(
                        () => api.updateStatus(complaint.id, { status: "In Progress", note: "Accepted and started work on site." }),
                        "Task moved to In Progress."
                      )
                    }
                  >
                    Accept & Start Work
                  </button>
                )}
                {complaint.status === "In Progress" && (
                  <>
                    <textarea
                      className="textarea"
                      style={{ minHeight: 80 }}
                      placeholder="Enter resolution summary (parts replaced, verification performed)..."
                      value={resolutionNotes}
                      onChange={(e) => setResolutionNotes(e.target.value)}
                    />
                    <button
                      className="btn btn-teal"
                      disabled={busy}
                      onClick={() =>
                        act(
                          () =>
                            api.updateStatus(complaint.id, {
                              status: "Resolved",
                              resolution_notes: resolutionNotes || "Resolved and tested on-site.",
                            }),
                          "Marked complaint as Resolved."
                        )
                      }
                    >
                      Mark as Resolved
                    </button>
                  </>
                )}
                {["Resolved", "Closed"].includes(complaint.status) && (
                  <p className="card-subtitle">No further technician actions required.</p>
                )}
              </div>
            )}

            {/* Resident Actions */}
            {user?.role === "resident" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {complaint.status === "Resolved" && (
                  <button
                    className="btn btn-teal"
                    disabled={busy}
                    onClick={() =>
                      act(
                        () => api.updateStatus(complaint.id, { status: "Closed", note: "Confirmed resolved by resident." }),
                        "Complaint closed. Thank you for confirming!"
                      )
                    }
                  >
                    Confirm & Close Complaint
                  </button>
                )}
                {["Resolved", "Closed"].includes(complaint.status) && (
                  <>
                    <textarea
                      className="textarea"
                      style={{ minHeight: 72 }}
                      placeholder="If the issue is still unresolved, explain why to reopen..."
                      value={reopenReason}
                      onChange={(e) => setReopenReason(e.target.value)}
                    />
                    <button
                      className="btn btn-danger"
                      disabled={busy || reopenReason.trim().length < 5}
                      onClick={() =>
                        act(
                          () => api.reopenComplaint(complaint.id, reopenReason),
                          "Complaint reopened and flagged for manager review."
                        )
                      }
                    >
                      Reopen Unresolved Issue
                    </button>
                  </>
                )}
                {!["Resolved", "Closed"].includes(complaint.status) && (
                  <p className="card-subtitle">
                    Your ticket is currently <strong>{complaint.status}</strong>. You will be notified once resolved.
                  </p>
                )}
              </div>
            )}

            {/* Manager Actions */}
            {user?.role === "manager" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                {!["Resolved", "Closed"].includes(complaint.status) && complaint.recommendations?.length > 0 && (
                  <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                    <label className="form-label">Smart Staff Assignment / Reassign</label>
                    <select
                      className="select"
                      value={selectedStaff}
                      onChange={(e) => setSelectedStaff(e.target.value)}
                    >
                      {complaint.recommendations.map((r) => (
                        <option key={r.staff_id} value={r.staff_id}>
                          {r.full_name} ({r.primary_category}) · Score {r.match_score} · {r.active_task_count}/{r.max_active_tasks}
                        </option>
                      ))}
                    </select>
                    <input
                      className="input"
                      placeholder="Optional assignment reason"
                      value={assignReason}
                      onChange={(e) => setAssignReason(e.target.value)}
                    />
                    <button
                      className="btn btn-primary btn-sm"
                      disabled={busy || !selectedStaff}
                      onClick={() =>
                        act(
                          () =>
                            api.assignComplaint(complaint.id, {
                              staff_id: Number(selectedStaff),
                              reason: assignReason || undefined,
                            }),
                          "Staff assignment updated."
                        )
                      }
                    >
                      {complaint.assigned_staff_id ? "Reassign Technician" : "Assign Technician"}
                    </button>
                  </div>
                )}

                <div style={{ borderTop: "1px solid var(--border-subtle)", paddingTop: 12, display: "flex", flexDirection: "column", gap: 8 }}>
                  <label className="form-label">Review / Override ML Category</label>
                  <select className="select" value={overrideCat} onChange={(e) => setOverrideCat(e.target.value)}>
                    {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                  </select>
                  <button
                    className="btn btn-secondary btn-sm"
                    disabled={busy}
                    onClick={() =>
                      act(
                        () => api.overrideCategory(complaint.id, { final_category: overrideCat }),
                        "Category confirmed by manager."
                      )
                    }
                  >
                    Save Category
                  </button>
                </div>

                {complaint.is_disputed && (
                  <button
                    className="btn btn-teal btn-sm"
                    disabled={busy}
                    onClick={() =>
                      act(
                        () => api.resolveDispute(complaint.id, "Reviewed and resolved by manager."),
                        "Dispute cleared."
                      )
                    }
                  >
                    Mark Dispute Resolved
                  </button>
                )}
              </div>
            )}
          </div>

          {/* ML Confidence Panel */}
          <div className="card card-obsidian blueprint-grid">
            <div className="mono" style={{ fontSize: 10.5, color: "#9AA5AE", textTransform: "uppercase" }}>
              ML Classification Breakdown
            </div>
            <div style={{ fontFamily: "var(--font-display)", fontSize: 20, fontWeight: 700, color: "#fff", marginTop: 4 }}>
              {complaint.predicted_category}
            </div>
            <div className="mono" style={{ fontSize: 12, color: "#6EE7B7", marginBottom: 12 }}>
              {(complaint.ml_confidence * 100).toFixed(1)}% confidence · {complaint.ml_model_name}
            </div>
            {complaint.ml_probabilities && (
              <div style={{ display: "flex", flexDirection: "column", gap: 7 }}>
                {Object.entries(complaint.ml_probabilities)
                  .slice(0, 4)
                  .map(([cat, prob]) => (
                    <div key={cat}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11.5, color: "#CBD5E1" }}>
                        <span>{cat}</span>
                        <span className="mono">{(prob * 100).toFixed(1)}%</span>
                      </div>
                      <div className="progress-track" style={{ height: 5, background: "#29333C", marginTop: 2 }}>
                        <div className="progress-fill" style={{ width: `${Math.max(prob * 100, 1)}%` }} />
                      </div>
                    </div>
                  ))}
              </div>
            )}
          </div>

          {/* Assignment Metadata */}
          <div className="card">
            <h3 className="card-title" style={{ marginBottom: 10 }}>Parties</h3>
            <div style={{ display: "flex", flexDirection: "column", gap: 8, fontSize: 13 }}>
              <div>
                <span style={{ color: "var(--text-muted)" }}>Resident: </span>
                <strong>{complaint.resident_name}</strong> ({complaint.unit_number})
              </div>
              <div>
                <span style={{ color: "var(--text-muted)" }}>Assigned Technician: </span>
                <strong>{complaint.assigned_staff_name || "Unassigned"}</strong>
                {complaint.assigned_staff_code ? ` (${complaint.assigned_staff_code})` : ""}
              </div>
              <div>
                <span style={{ color: "var(--text-muted)" }}>Reopen Count: </span>
                <span className="mono">{complaint.reopen_count}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Layout>
  );
}
