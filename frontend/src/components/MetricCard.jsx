export default function MetricCard({ label, value, hint, accent = "#2B4C7E", icon }) {
  return (
    <div className="kpi-card" style={{ "--kpi-accent": accent }}>
      <div className="kpi-top">
        <span className="kpi-label">{label}</span>
        {icon && <div className="kpi-icon-wrap">{icon}</div>}
      </div>
      <div className="kpi-value tabular">{value}</div>
      {hint && <div className="kpi-hint">{hint}</div>}
    </div>
  );
}
