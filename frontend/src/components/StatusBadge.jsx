export default function StatusBadge({ status }) {
  const key = String(status || "Submitted").toLowerCase().replace(/\s+/g, "-");
  return (
    <span className={`badge badge-${key}`}>
      <span className="badge-dot" />
      {status}
    </span>
  );
}
