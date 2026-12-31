import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import ComplaintTable from "../components/ComplaintTable";
import { Icons } from "../components/Icons";
import Layout from "../components/Layout";
import MetricCard from "../components/MetricCard";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

export default function ResidentDashboard() {
  const { user } = useAuth();
  const [analytics, setAnalytics] = useState(null);
  const [complaints, setComplaints] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.residentAnalytics(), api.listComplaints()])
      .then(([an, list]) => {
        setAnalytics(an);
        setComplaints(list);
      })
      .finally(() => setLoading(false));
  }, []);

  const kpis = analytics?.kpis || {
    total_submitted: 0,
    pending: 0,
    resolved: 0,
    awaiting_closure: 0,
  };

  return (
    <Layout
      title="Resident Hub"
      subtitle={`${user?.block_name || "Your Block"} · Unit ${user?.unit_number || ""}`}
      actions={
        <Link to="/resident/new" className="btn btn-primary btn-sm">
          <Icons.Plus size={15} />
          New Complaint
        </Link>
      }
    >
      <div className="kpi-grid">
        <MetricCard
          label="Total Submitted"
          value={kpis.total_submitted}
          hint="Your apartment history"
          accent="#2B4C7E"
          icon={<Icons.Ticket size={17} />}
        />
        <MetricCard
          label="In Progress / Pending"
          value={kpis.pending}
          hint="Active maintenance tickets"
          accent="#D95D39"
          icon={<Icons.Clock size={17} />}
        />
        <MetricCard
          label="Resolved"
          value={kpis.resolved}
          hint="Completed repairs"
          accent="#0F766E"
          icon={<Icons.Check size={17} />}
        />
        <MetricCard
          label="Awaiting Confirmation"
          value={kpis.awaiting_closure}
          hint="Close or reopen if unresolved"
          accent="#B45309"
          icon={<Icons.Alert size={17} />}
        />
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">My Maintenance Complaints</h3>
            <p className="card-subtitle">
              Track AI categorization, assigned technician, and resolution status
            </p>
          </div>
          <Link to="/resident/new" className="btn btn-secondary btn-sm">
            Submit Issue
          </Link>
        </div>

        {loading ? (
          <div className="loading-center">
            <div className="spinner" />
          </div>
        ) : (
          <ComplaintTable complaints={complaints} showBlock={false} />
        )}
      </div>
    </Layout>
  );
}
