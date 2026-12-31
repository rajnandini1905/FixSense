import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import ComplaintTable from "../components/ComplaintTable";
import Layout from "../components/Layout";
import { api } from "../services/api";

const STATUSES = ["Submitted", "Assigned", "In Progress", "Resolved", "Closed"];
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
const URGENCIES = ["Critical", "High", "Medium", "Low"];

export default function ManagerComplaints() {
  const [searchParams] = useSearchParams();
  const [complaints, setComplaints] = useState([]);
  const [blocks, setBlocks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [filters, setFilters] = useState({
    search: "",
    status: "",
    category: "",
    urgency: "",
    block_id: "",
    needs_review: "",
    disputed_only: searchParams.get("disputed_only") === "true" ? "true" : "",
    overdue_only: searchParams.get("overdue_only") === "true" ? "true" : "",
  });

  useEffect(() => {
    api.listBlocks().then(setBlocks).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    setError("");
    api
      .listComplaints(filters)
      .then(setComplaints)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [filters]);

  const setField = (key, val) => setFilters((prev) => ({ ...prev, [key]: val }));

  const clearFilters = () =>
    setFilters({
      search: "",
      status: "",
      category: "",
      urgency: "",
      block_id: "",
      needs_review: "",
      disputed_only: "",
      overdue_only: "",
    });

  return (
    <Layout
      title="All Complaints"
      subtitle="Search, filter, review low-confidence ML predictions, and track SLA escalations"
    >
      <div className="card" style={{ marginBottom: 18, padding: 18 }}>
        <div className="toolbar" style={{ marginBottom: 10 }}>
          <input
            className="input search-input"
            placeholder="Search reference code, title, description, or unit..."
            value={filters.search}
            onChange={(e) => setField("search", e.target.value)}
          />
          <select
            className="select"
            value={filters.status}
            onChange={(e) => setField("status", e.target.value)}
          >
            <option value="">All Statuses</option>
            {STATUSES.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <select
            className="select"
            value={filters.category}
            onChange={(e) => setField("category", e.target.value)}
          >
            <option value="">All Categories</option>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
          <select
            className="select"
            value={filters.urgency}
            onChange={(e) => setField("urgency", e.target.value)}
          >
            <option value="">All Urgencies</option>
            {URGENCIES.map((u) => (
              <option key={u} value={u}>{u}</option>
            ))}
          </select>
          <select
            className="select"
            value={filters.block_id}
            onChange={(e) => setField("block_id", e.target.value)}
          >
            <option value="">All Blocks</option>
            {blocks.map((b) => (
              <option key={b.id} value={b.id}>{b.name}</option>
            ))}
          </select>
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
          <button
            className={`btn btn-sm ${filters.needs_review === "true" ? "btn-dark" : "btn-secondary"}`}
            onClick={() => setField("needs_review", filters.needs_review === "true" ? "" : "true")}
          >
            Low ML Confidence
          </button>
          <button
            className={`btn btn-sm ${filters.disputed_only === "true" ? "btn-dark" : "btn-secondary"}`}
            onClick={() => setField("disputed_only", filters.disputed_only === "true" ? "" : "true")}
          >
            Disputed Only
          </button>
          <button
            className={`btn btn-sm ${filters.overdue_only === "true" ? "btn-primary" : "btn-secondary"}`}
            onClick={() => setField("overdue_only", filters.overdue_only === "true" ? "" : "true")}
          >
            SLA Overdue (&gt;3d)
          </button>
          <button className="btn btn-ghost btn-sm" onClick={clearFilters}>
            Reset Filters
          </button>
          <span
            className="mono"
            style={{ marginLeft: "auto", fontSize: 12, color: "var(--text-muted)" }}
          >
            {complaints.length} record(s)
          </span>
        </div>
      </div>

      {error && (
        <div className="alert alert-error" style={{ marginBottom: 16 }}>
          {error}
        </div>
      )}

      {loading ? (
        <div className="loading-center">
          <div className="spinner" />
          <span>Loading complaints...</span>
        </div>
      ) : (
        <ComplaintTable complaints={complaints} />
      )}
    </Layout>
  );
}
