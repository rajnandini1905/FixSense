export default function UrgencyBadge({ urgency }) {
  const key = String(urgency || "Medium").toLowerCase();
  return <span className={`badge badge-urgency-${key}`}>{urgency}</span>;
}
