import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Icons } from "../components/Icons";
import Layout from "../components/Layout";
import UrgencyBadge from "../components/UrgencyBadge";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

export default function NewComplaint() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [preview, setPreview] = useState(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handlePreview = async () => {
    if (description.trim().length < 10) {
      setError("Enter at least a short description before running AI preview.");
      return;
    }
    setError("");
    setPreviewLoading(true);
    try {
      const res = await api.predict(title, description);
      setPreview(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const created = await api.createComplaint({
        title: title.trim(),
        description: description.trim(),
        auto_assign: true,
      });
      navigate(`/complaints/${created.id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Layout
      title="Submit Complaint"
      subtitle={`${user?.block_name || ""} · Unit ${user?.unit_number || ""} — AI-assisted triage`}
    >
      <div className="grid-sidebar-right">
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Describe the Maintenance Issue</h3>
              <p className="card-subtitle">
                FixSense will automatically classify your complaint, detect urgency, and assign the best technician.
              </p>
            </div>
          </div>

          {error && (
            <div className="alert alert-error" style={{ marginBottom: 16 }}>
              <Icons.Alert size={16} />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div className="form-group">
              <label className="form-label" htmlFor="title">Complaint Title</label>
              <input
                id="title"
                className="input"
                required
                minLength={5}
                maxLength={200}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Kitchen sink drain pipe leaking underneath cabinet"
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="description">Detailed Description</label>
              <textarea
                id="description"
                className="textarea"
                required
                minLength={15}
                maxLength={3000}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Share what happened, exact room/location, when it started, and any safety hazards..."
                style={{ minHeight: 150 }}
              />
            </div>

            <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={handlePreview}
                disabled={previewLoading}
              >
                <Icons.Sparkles size={15} />
                {previewLoading ? "Analyzing..." : "Preview AI Category"}
              </button>
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                {submitting ? "Submitting & Assigning..." : "Submit Complaint"}
              </button>
            </div>
          </form>
        </div>

        <div className="card card-obsidian blueprint-grid">
          <div className="card-header">
            <div>
              <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <Icons.Brain size={17} /> AI Triage Preview
              </h3>
              <p style={{ fontSize: 12.5, color: "#9AA5AE", marginTop: 2 }}>
                Live prediction from trained ML model
              </p>
            </div>
          </div>

          {!preview ? (
            <div style={{ color: "#97A2AB", fontSize: 13.5, lineHeight: 1.6 }}>
              Enter your issue details and click <strong>Preview AI Category</strong> to see how
              FixSense classifies the report and evaluates safety urgency before submitting.
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              <div>
                <div className="mono" style={{ fontSize: 10.5, color: "#9AA5AE", textTransform: "uppercase" }}>
                  Predicted Category
                </div>
                <div style={{ fontFamily: "var(--font-display)", fontSize: 24, fontWeight: 700, color: "#fff" }}>
                  {preview.predicted_category}
                </div>
                <div className="mono" style={{ fontSize: 12, color: "#6EE7B7", marginTop: 3 }}>
                  {(preview.confidence * 100).toFixed(1)}% confidence · {preview.model_name}
                </div>
              </div>

              <div>
                <div className="mono" style={{ fontSize: 10.5, color: "#9AA5AE", textTransform: "uppercase", marginBottom: 6 }}>
                  Safety Urgency Level
                </div>
                <UrgencyBadge urgency={preview.urgency} />
                <ul style={{ margin: "8px 0 0 18px", padding: 0, fontSize: 12.5, color: "#CBD5E1" }}>
                  {preview.urgency_reasons.map((r) => (
                    <li key={r}>{r}</li>
                  ))}
                </ul>
              </div>

              {preview.needs_manager_review && (
                <div className="alert alert-warning">
                  <Icons.Alert size={16} />
                  <span>Low confidence prediction — will be routed to the manager for review before dispatch.</span>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
}
