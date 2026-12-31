import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { BlockComparisonChart, HorizontalBarChart, TrendLineChart } from "../components/Charts";
import { Icons } from "../components/Icons";
import Layout from "../components/Layout";
import MetricCard from "../components/MetricCard";
import { api } from "../services/api";

export default function ManagerDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    api
      .managerAnalytics()
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <Layout title="Command Center" subtitle="Real-time apartment maintenance intelligence">
        <div className="loading-center">
          <div className="spinner" />
          <span>Aggregating live metrics...</span>
        </div>
      </Layout>
    );
  }

  if (error || !data) {
    return (
      <Layout title="Command Center">
        <div className="alert alert-error">{error || "Unable to load analytics."}</div>
      </Layout>
    );
  }

  const { kpis, by_category, by_block, trends, staff_workload, recurring_alerts } = data;

  return (
    <Layout
      title="Command Center"
      subtitle="Live complaint triage, recurring defect detection & technician capacity"
      actions={
        <Link to="/manager/intelligence" className="btn btn-dark btn-sm">
          <Icons.Brain size={15} />
          AI & Recurring Lab
        </Link>
      }
    >
      {/* Primary KPI Row */}
      <div className="kpi-grid">
        <MetricCard
          label="Total Complaints"
          value={kpis.total_complaints}
          hint={`Avg ML confidence ${(kpis.avg_ml_confidence * 100).toFixed(1)}%`}
          accent="#2B4C7E"
          icon={<Icons.Ticket size={17} />}
        />
        <MetricCard
          label="Pending"
          value={kpis.pending_complaints}
          hint={`${kpis.sla_overdue} overdue (>3 days)`}
          accent="#D95D39"
          icon={<Icons.Clock size={17} />}
        />
        <MetricCard
          label="In Progress"
          value={kpis.in_progress_complaints}
          hint="Currently being serviced"
          accent="#B45309"
          icon={<Icons.Wrench size={17} />}
        />
        <MetricCard
          label="Resolved"
          value={kpis.resolved_complaints}
          hint="Resolved or resident-closed"
          accent="#0F766E"
          icon={<Icons.Check size={17} />}
        />
        <MetricCard
          label="Urgent Open"
          value={kpis.urgent_complaints}
          hint={`${kpis.disputed_complaints} disputed · ${kpis.needs_review} ML review`}
          accent="#B91C1C"
          icon={<Icons.Alert size={17} />}
        />
      </div>

      {/* Attention Strip */}
      {(kpis.sla_overdue > 0 || kpis.disputed_complaints > 0 || kpis.recurring_clusters > 0) && (
        <div
          className="card card-obsidian blueprint-grid"
          style={{
            marginBottom: 20,
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 14,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div
              style={{
                width: 40,
                height: 40,
                borderRadius: 11,
                background: "rgba(217,93,57,0.2)",
                color: "#F3A48C",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              <Icons.Repeat size={20} />
            </div>
            <div>
              <div style={{ fontFamily: "var(--font-display)", fontWeight: 600, fontSize: 15 }}>
                Manager Attention Required
              </div>
              <div style={{ fontSize: 12.5, color: "#A9B4BD" }}>
                {kpis.recurring_clusters} recurring 7-day issue cluster(s) · {kpis.sla_overdue} complaint(s)
                past 3-day SLA · {kpis.disputed_complaints} disputed
              </div>
            </div>
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button
              className="btn btn-primary btn-sm"
              onClick={() => navigate("/manager/complaints?overdue_only=true")}
            >
              Review SLA Overdue
            </button>
            <button
              className="btn btn-secondary btn-sm"
              onClick={() => navigate("/manager/complaints?disputed_only=true")}
            >
              View Disputed
            </button>
          </div>
        </div>
      )}

      {/* Trend & Category Charts */}
      <div className="grid-sidebar-right" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Complaint Volume & Resolution Trend</h3>
              <p className="card-subtitle">Rolling 14-day submissions vs resolved tickets</p>
            </div>
          </div>
          <TrendLineChart data={trends} />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Distribution by Category</h3>
              <p className="card-subtitle">Classified across 8 maintenance domains</p>
            </div>
          </div>
          <HorizontalBarChart data={by_category} labelKey="category" valueKey="count" />
        </div>
      </div>

      {/* Block Distribution & Recurring Issue Alerts */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Tower / Block Breakdown</h3>
              <p className="card-subtitle">Open vs resolved complaints per apartment block</p>
            </div>
            <Link to="/manager/people" className="btn btn-ghost btn-sm">
              Manage Blocks
            </Link>
          </div>
          <BlockComparisonChart data={by_block} />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Recurring Issue Alerts</h3>
              <p className="card-subtitle">TF-IDF + cosine similarity clusters (7-day window)</p>
            </div>
            <Link to="/manager/intelligence" className="btn btn-ghost btn-sm">
              Open Lab
            </Link>
          </div>
          {recurring_alerts.length === 0 ? (
            <div className="empty-state" style={{ padding: "24px 12px" }}>
              <h4>No recurring clusters detected</h4>
              <p>All recent complaints appear isolated across apartment blocks.</p>
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 11 }}>
              {recurring_alerts.map((cl) => (
                <div
                  key={cl.cluster_id}
                  style={{
                    padding: "13px 15px",
                    borderRadius: 12,
                    border: "1px solid var(--border-subtle)",
                    background: "#FAF8F4",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                    <span style={{ fontWeight: 600, fontSize: 13.5 }}>
                      {cl.block_name} · {cl.category}
                    </span>
                    <span className="badge badge-urgency-high">
                      {cl.complaint_count} reports
                    </span>
                  </div>
                  <p style={{ fontSize: 12.5, color: "var(--text-secondary)", marginTop: 4 }}>
                    {cl.summary}
                  </p>
                  <div
                    className="mono"
                    style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 6 }}
                  >
                    Units: {cl.affected_units.join(", ")} · Avg similarity:{" "}
                    {(cl.avg_similarity * 100).toFixed(0)}%
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Staff Workload Table */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Maintenance Team Workload & Performance</h3>
            <p className="card-subtitle">Live task capacity used by the intelligent auto-assigner</p>
          </div>
          <Link to="/manager/people" className="btn btn-secondary btn-sm">
            Manage Staff
          </Link>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Technician</th>
                <th>Primary Expertise</th>
                <th>Availability</th>
                <th>Active Load</th>
                <th>Resolved</th>
                <th>Avg Resolution</th>
              </tr>
            </thead>
            <tbody>
              {staff_workload.map((s) => {
                const loadPct = Math.min((s.active_tasks / Math.max(s.max_active_tasks, 1)) * 100, 100);
                return (
                  <tr key={s.staff_id}>
                    <td>
                      <div style={{ fontWeight: 600 }}>{s.full_name}</div>
                      <div className="mono" style={{ fontSize: 11, color: "var(--text-muted)" }}>
                        {s.employee_code}
                      </div>
                    </td>
                    <td>
                      <span className="badge badge-category">{s.primary_category}</span>
                    </td>
                    <td>
                      <span
                        className={`badge ${s.is_available ? "badge-resolved" : "badge-closed"}`}
                      >
                        {s.is_available ? "Available" : "Unavailable"}
                      </span>
                    </td>
                    <td style={{ minWidth: 160 }}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, marginBottom: 4 }}>
                        <span className="mono">{s.active_tasks}/{s.max_active_tasks}</span>
                        <span className="mono" style={{ color: "var(--text-muted)" }}>{loadPct.toFixed(0)}%</span>
                      </div>
                      <div className="progress-track" style={{ height: 6 }}>
                        <div
                          className="progress-fill"
                          style={{
                            width: `${loadPct}%`,
                            background: loadPct >= 85 ? "#D95D39" : "#0F766E",
                          }}
                        />
                      </div>
                    </td>
                    <td className="mono" style={{ fontWeight: 600 }}>{s.resolved_tasks}</td>
                    <td className="mono" style={{ color: "var(--text-secondary)" }}>
                      {s.avg_resolution_hours !== null ? `${s.avg_resolution_hours} hrs` : "—"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </Layout>
  );
}
