/* Crisp, dependency-free responsive SVG charts for FixSense analytics */

const PALETTE = [
  "#D95D39",
  "#0F766E",
  "#2B4C7E",
  "#C2840A",
  "#5B4B8A",
  "#6B7280",
  "#0284C7",
  "#9D174D",
];

export function HorizontalBarChart({ data, labelKey = "category", valueKey = "count", color }) {
  const max = Math.max(...data.map((d) => d[valueKey] || 0), 1);
  if (!data.length) {
    return <p className="card-subtitle">No data available yet.</p>;
  }
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 11 }}>
      {data.map((item, idx) => {
        const val = item[valueKey] || 0;
        const pct = Math.max((val / max) * 100, val > 0 ? 4 : 0);
        const barColor = color || PALETTE[idx % PALETTE.length];
        return (
          <div key={item[labelKey]}>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                fontSize: 12.5,
                marginBottom: 4,
              }}
            >
              <span style={{ fontWeight: 500, color: "var(--text-primary)" }}>{item[labelKey]}</span>
              <span className="mono" style={{ fontWeight: 600, color: "var(--text-secondary)" }}>
                {val}
              </span>
            </div>
            <div className="progress-track" style={{ height: 9 }}>
              <div
                className="progress-fill"
                style={{ width: `${pct}%`, background: barColor }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function BlockComparisonChart({ data }) {
  if (!data.length) {
    return <p className="card-subtitle">No apartment blocks configured.</p>;
  }
  const max = Math.max(...data.map((b) => b.total || 0), 1);
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      {data.map((b) => {
        const openPct = (b.open / max) * 100;
        const resPct = (b.resolved / max) * 100;
        return (
          <div key={b.block_id}>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "baseline",
                marginBottom: 5,
              }}
            >
              <div>
                <span style={{ fontWeight: 600, fontSize: 13 }}>{b.block_name}</span>
                <span
                  className="mono"
                  style={{ fontSize: 11, color: "var(--text-muted)", marginLeft: 8 }}
                >
                  {b.block_code}
                </span>
              </div>
              <span className="mono" style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                {b.open} open · {b.resolved} done
              </span>
            </div>
            <div
              style={{
                display: "flex",
                height: 11,
                borderRadius: 999,
                background: "var(--bg-surface-muted)",
                overflow: "hidden",
              }}
            >
              <div style={{ width: `${openPct}%`, background: "#D95D39", transition: "width 0.35s" }} />
              <div style={{ width: `${resPct}%`, background: "#0F766E", transition: "width 0.35s" }} />
            </div>
          </div>
        );
      })}
      <div style={{ display: "flex", gap: 16, fontSize: 11.5, color: "var(--text-muted)", marginTop: 4 }}>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
          <span style={{ width: 9, height: 9, borderRadius: 2, background: "#D95D39" }} /> Open
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
          <span style={{ width: 9, height: 9, borderRadius: 2, background: "#0F766E" }} /> Resolved / Closed
        </span>
      </div>
    </div>
  );
}

export function TrendLineChart({ data }) {
  if (!data || !data.length) {
    return <p className="card-subtitle">No trend data available.</p>;
  }
  const width = 640;
  const height = 210;
  const padL = 32;
  const padR = 16;
  const padT = 18;
  const padB = 34;
  const chartW = width - padL - padR;
  const chartH = height - padT - padB;
  const maxVal = Math.max(
    ...data.flatMap((d) => [d.submitted || 0, d.resolved || 0]),
    2
  );

  const xFor = (i) => padL + (data.length === 1 ? chartW / 2 : (i / (data.length - 1)) * chartW);
  const yFor = (v) => padT + chartH - (v / maxVal) * chartH;

  const submittedPath = data
    .map((d, i) => `${i === 0 ? "M" : "L"} ${xFor(i)} ${yFor(d.submitted)}`)
    .join(" ");
  const resolvedPath = data
    .map((d, i) => `${i === 0 ? "M" : "L"} ${xFor(i)} ${yFor(d.resolved)}`)
    .join(" ");

  const ticks = [0, Math.round(maxVal / 2), maxVal];

  return (
    <div>
      <svg viewBox={`0 0 ${width} ${height}`} style={{ width: "100%", height: "auto", display: "block" }}>
        {ticks.map((t) => (
          <g key={t}>
            <line
              x1={padL}
              y1={yFor(t)}
              x2={width - padR}
              y2={yFor(t)}
              stroke="#E9E6DE"
              strokeDasharray="3 4"
            />
            <text
              x={padL - 8}
              y={yFor(t) + 4}
              textAnchor="end"
              fontSize="10"
              fill="#7B848B"
              fontFamily="JetBrains Mono, monospace"
            >
              {t}
            </text>
          </g>
        ))}

        <path d={submittedPath} fill="none" stroke="#D95D39" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
        <path d={resolvedPath} fill="none" stroke="#0F766E" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />

        {data.map((d, i) => (
          <g key={d.date}>
            {d.submitted > 0 && (
              <circle cx={xFor(i)} cy={yFor(d.submitted)} r="3.5" fill="#D95D39" />
            )}
            {d.resolved > 0 && (
              <circle cx={xFor(i)} cy={yFor(d.resolved)} r="3.5" fill="#0F766E" />
            )}
            {(i === 0 || i === data.length - 1 || i % 3 === 0) && (
              <text
                x={xFor(i)}
                y={height - 10}
                textAnchor="middle"
                fontSize="10"
                fill="#7B848B"
                fontFamily="JetBrains Mono, monospace"
              >
                {d.label}
              </text>
            )}
          </g>
        ))}
      </svg>
      <div style={{ display: "flex", gap: 18, fontSize: 12, color: "var(--text-muted)", marginTop: 8 }}>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
          <span style={{ width: 12, height: 3, borderRadius: 2, background: "#D95D39" }} /> Submitted
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
          <span style={{ width: 12, height: 3, borderRadius: 2, background: "#0F766E" }} /> Resolved
        </span>
      </div>
    </div>
  );
}
