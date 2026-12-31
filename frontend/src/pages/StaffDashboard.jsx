import { useEffect, useState } from "react";
import ComplaintTable from "../components/ComplaintTable";
import { Icons } from "../components/Icons";
import Layout from "../components/Layout";
import MetricCard from "../components/MetricCard";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

export default function StaffDashboard() {
  const { user } = useAuth();
  const [analytics, setAnalytics] = useState(null);
  const [complaints, setComplaints] = useState([]);
  const [tab, setTab] = useState("active");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.staffAnalytics(), api.listComplaints()])
      .then(([an, list]) => {
        setAnalytics(an);
        setComplaints(list);
      })
      .finally(() => setLoading(false));
  }, []);

  const kpis = analytics?.kpis || {
    total_assigned: 0,
    pending_tasks: 0,
    in_progress_tasks: 0,
    completed_tasks: 0,
    urgent_tasks: 0,
  };

  const activeList = complaints.filter((c) => ["Assigned", "In Progress"].includes(c.status));
  const doneList = complaints.filter((c) => ["Resolved", "Closed"].includes(c.status));

  return (
    <Layout
      title="Technician Queue"
      subtitle={`${user?.primary_category || "Maintenance"} Specialist · ${user?.employee_code || ""}`}
    >
      <div className="kpi-grid">
        <MetricCard
          label="Assigned Total"
          value={kpis.total_assigned}
          hint="Your lifetime tickets"
          accent="#2B4C7E"
          icon={<Icons.Ticket size={17} />}
        />
        <MetricCard
          label="Pending Acceptance"
          value={kpis.pending_tasks}
          hint="Awaiting start"
          accent="#D95D39"
          icon={<Icons.Clock size={17} />}
        />
        <MetricCard
          label="In Progress"
          value={kpis.in_progress_tasks}
          hint="Active on-site work"
          accent="#B45309"
          icon={<Icons.Wrench size={17} />}
        />
        <MetricCard
          label="Completed"
          value={kpis.completed_tasks}
          hint="Resolved or closed"
          accent="#0F766E"
          icon={<Icons.Check size={17} />}
        />
        <MetricCard
          label="Urgent Tasks"
          value={kpis.urgent_tasks}
          hint="High / Critical priority"
          accent="#B91C1C"
          icon={<Icons.Alert size={17} />}
        />
      </div>

      <div className="tabs">
        <button className={`tab-btn ${tab === "active" ? "active" : ""}`} onClick={() => setTab("active")}>
          Active Queue ({activeList.length})
        </button>
        <button className={`tab-btn ${tab === "history" ? "active" : ""}`} onClick={() => setTab("history")}>
          Completed History ({doneList.length})
        </button>
      </div>

      {loading ? (
        <div className="loading-center">
          <div className="spinner" />
        </div>
      ) : (
        <ComplaintTable complaints={tab === "active" ? activeList : doneList} showStaff={false} />
      )}
    </Layout>
  );
}
