import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Icons } from "../components/Icons";
import Layout from "../components/Layout";
import UrgencyBadge from "../components/UrgencyBadge";
import { api } from "../services/api";

export default function ManagerIntelligence() {
  const [evalReport, setEvalReport] = useState(null);
  const [recurring, setRecurring] = useState(null);
  const [windowDays, setWindowDays] = useState(7);
  const [threshold, setThreshold] = useState(0.28);
  const [loading, setLoading] = useState(true);
  const [sandboxTitle, setSandboxTitle] = useState("Sparking socket in living room");
  const [sandboxDesc, setSandboxDesc] = useState("Power outlet behind the television started sparking with a burning plastic smell and tripped the breaker.");
  const [prediction, setPrediction] = useState(null);
  const [predicting, setPredicting] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    Promise.all([api.evaluation(), api.recurringAnalytics(windowDays, threshold)])
      .then(([ev, rec]) => {
        setEvalReport(ev);
        setRecurring(rec);
      })
      .finally(() => setLoading(false));
  }, []);

  const refreshRecurring = async () => {
    const rec = await api.recurringAnalytics(windowDays, threshold);
    setRecurring(rec);
  };

  const runSandbox = async (e) => {
    e.preventDefault();
    setPredicting(true);
    try {
      const res = await api.predict(sandboxTitle, sandboxDesc);
      setPrediction(res);
    } finally {
      setPredicting(false);
    }
  };

  if (loading) {
    return (
      <Layout title="AI & Recurring Lab" subtitle="Model benchmarks, live inference & similarity clustering">
        <div className="loading-center">
          <div className="spinner" />
          <span>Loading ML evaluation report...</span>
        </div>
      </Layout>
    );
  }

  return (
    <Layout
      title="AI & Recurring Lab"
      subtitle="Live trained Scikit-learn model metrics, interactive classifier sandbox & 7-day cosine clustering"
    >
      {/* Interactive ML Inference Sandbox */}
      <div className="card card-obsidian blueprint-grid" style={{ marginBottom: 20 }}>
        <div className="card-header">
          <div>
            <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Icons.Sparkles size={16} /> Live Complaint Classifier & Urgency Sandbox
            </h3>
            <p style={{ fontSize: 12.5, color: "#9AA5AE", marginTop: 2 }}>
              Calls the live FastAPI <code className="mono">/api/ml/predict</code> endpoint powered by{" "}
              {evalReport?.selected_model}
            </p>
          </div>
        </div>
        <div className="grid-2" style={{ marginBottom: 0 }}>
          <form onSubmit={runSandbox} style={{ display: "flex", flexDirection: "column", gap: 11 }}>
            <input
              className="input"
              style={{ background: "#1B2227", borderColor: "#303A43", color: "#F4F2ED" }}
              value={sandboxTitle}
              onChange={(e) => setSandboxTitle(e.target.value)}
              placeholder="Complaint title"
            />
            <textarea
              className="textarea"
              style={{ background: "#1B2227", borderColor: "#303A43", color: "#F4F2ED", minHeight: 88 }}
              value={sandboxDesc}
              onChange={(e) => setSandboxDesc(e.target.value)}
              placeholder="Describe the maintenance issue..."
            />
            <button type="submit" className="btn btn-primary" disabled={predicting}>
              {predicting ? "Running ML pipeline..." : "Classify & Score Urgency"}
            </button>
          </form>

          <div
            style={{
              background: "#1B2227",
              border: "1px solid #303A43",
              borderRadius: 14,
              padding: 18,
            }}
          >
            {!prediction ? (
              <div style={{ color: "#8F9AA3", fontSize: 13 }}>
                Click <strong>Classify & Score Urgency</strong> to inspect live TF-IDF predictions,
                probability scores, confidence threshold routing, and separate rule-based hazard flags.
              </div>
            ) : (
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 12 }}>
                  <div>
                    <div className="mono" style={{ fontSize: 10.5, color: "#9AA5AE", textTransform: "uppercase" }}>
                      Predicted Category
                    </div>
                    <div style={{ fontFamily: "var(--font-display)", fontSize: 22, fontWeight: 700, color: "#fff" }}>
                      {prediction.predicted_category}
                    </div>
                  </div>
                  <div style={{ textAlign: "right" }}>
                    <UrgencyBadge urgency={prediction.urgency} />
                    <div className="mono" style={{ fontSize: 11.5, color: "#6EE7B7", marginTop: 5 }}>
                      {(prediction.confidence * 100).toFixed(1)}% confidence
                    </div>
                  </div>
                </div>

                {prediction.urgency_reasons?.length > 0 && (
                  <div style={{ fontSize: 12, color: "#F3A48C", marginBottom: 12 }}>
                    Urgency signal: {prediction.urgency_reasons.join(" · ")}
                  </div>
                )}

                <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                  {Object.entries(prediction.probabilities)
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
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Model Comparison Table */}
      {evalReport && (
        <div className="card" style={{ marginBottom: 20 }}>
          <div className="card-header">
            <div>
              <h3 className="card-title">Model Benchmark: Multinomial Naive Bayes vs SVM</h3>
              <p className="card-subtitle">
                Stratified 80/20 split on {evalReport.dataset_size} deduplicated unique complaints (
                {evalReport.train_size} train / {evalReport.test_size} test) · Zero Logistic Regression
              </p>
            </div>
            <span className="badge badge-resolved">Selected: {evalReport.selected_model}</span>
          </div>

          <div className="table-wrap" style={{ marginBottom: 16 }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Model</th>
                  <th>Accuracy</th>
                  <th>Macro Precision</th>
                  <th>Macro Recall</th>
                  <th>Macro F1</th>
                  <th>5-Fold CV F1</th>
                </tr>
              </thead>
              <tbody>
                {evalReport.models.map((m) => (
                  <tr key={m.name}>
                    <td style={{ fontWeight: 600 }}>
                      {m.name}
                      {m.name === evalReport.selected_model && (
                        <span className="badge badge-resolved" style={{ marginLeft: 8 }}>Active</span>
                      )}
                    </td>
                    <td className="mono">{(m.accuracy * 100).toFixed(2)}%</td>
                    <td className="mono">{(m.macro_precision * 100).toFixed(2)}%</td>
                    <td className="mono">{(m.macro_recall * 100).toFixed(2)}%</td>
                    <td className="mono" style={{ fontWeight: 700 }}>{(m.macro_f1 * 100).toFixed(2)}%</td>
                    <td className="mono">
                      {(m.cv_macro_f1_mean * 100).toFixed(2)}% ± {(m.cv_macro_f1_std * 100).toFixed(2)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="alert alert-info">
            <Icons.Brain size={16} />
            <span>
              <strong>Engineering transparency note:</strong> Because the training dataset is cleanly
              structured across 8 maintenance vocabularies, hold-out metrics are near 100%. In
              production, FixSense routes predictions below the configurable confidence threshold
              (<code className="mono">0.45</code>) to manual manager review to handle noisy or
              multi-issue resident complaints safely.
            </span>
          </div>
        </div>
      )}

      {/* Recurring Issue Clusters */}
      <div className="card">
        <div className="card-header" style={{ flexWrap: "wrap" }}>
          <div>
            <h3 className="card-title">Recurring Complaint Intelligence (TF-IDF + Cosine Similarity)</h3>
            <p className="card-subtitle">
              Detects similar maintenance complaints inside the same apartment block
            </p>
          </div>
          <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
            <label className="form-label" style={{ margin: 0 }}>Window</label>
            <select
              className="select"
              style={{ width: 105 }}
              value={windowDays}
              onChange={(e) => setWindowDays(Number(e.target.value))}
            >
              <option value={7}>7 days</option>
              <option value={14}>14 days</option>
              <option value={30}>30 days</option>
            </select>
            <label className="form-label" style={{ margin: 0 }}>Min Sim</label>
            <select
              className="select"
              style={{ width: 95 }}
              value={threshold}
              onChange={(e) => setThreshold(Number(e.target.value))}
            >
              <option value={0.2}>0.20</option>
              <option value={0.28}>0.28</option>
              <option value={0.4}>0.40</option>
            </select>
            <button className="btn btn-dark btn-sm" onClick={refreshRecurring}>
              Re-scan
            </button>
          </div>
        </div>

        {!recurring || recurring.clusters.length === 0 ? (
          <div className="empty-state">
            <h4>No recurring clusters in this window</h4>
            <p>Widen the day window or lower the similarity threshold to inspect broader patterns.</p>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            {recurring.clusters.map((cl) => (
              <div
                key={cl.cluster_id}
                style={{
                  border: "1px solid var(--border-subtle)",
                  borderRadius: 14,
                  padding: 16,
                  background: "#FAF8F4",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                  <div>
                    <span className="mono" style={{ fontSize: 11, color: "var(--accent-signal)", fontWeight: 600 }}>
                      {cl.cluster_id} · {cl.block_code}
                    </span>
                    <h4 style={{ fontSize: 16 }}>{cl.block_name} — {cl.category}</h4>
                  </div>
                  <div style={{ display: "flex", gap: 8 }}>
                    <span className="badge badge-category">{cl.complaint_count} grouped</span>
                    <span className="badge badge-urgency-high">
                      {(cl.avg_similarity * 100).toFixed(0)}% avg similarity
                    </span>
                  </div>
                </div>
                <p style={{ fontSize: 13, color: "var(--text-secondary)", margin: "6px 0 12px" }}>
                  {cl.summary} · Affected units: <strong>{cl.affected_units.join(", ")}</strong>
                </p>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                  {cl.complaints.map((c) => (
                    <button
                      key={c.id}
                      className="btn btn-secondary btn-sm"
                      onClick={() => navigate(`/complaints/${c.id}`)}
                    >
                      <span className="mono">{c.reference_code}</span> · {c.unit_number} · {c.title.slice(0, 32)}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </Layout>
  );
}
