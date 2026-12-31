import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Icons } from "../components/Icons";
import { useAuth } from "../context/AuthContext";

const SHOW_DEMO = import.meta.env.VITE_SHOW_DEMO_LOGINS === "true";

const DEMO_ACCOUNTS = [
  { label: "Manager", email: "manager@fixsense.io", pwd: "Manager@123", note: "Full analytics & triage" },
  { label: "Resident", email: "resident@fixsense.io", pwd: "Resident@123", note: "Unit A-402" },
  { label: "Staff", email: "staff@fixsense.io", pwd: "Staff@123", note: "Plumbing · EMP-101" },
];

export default function LandingLogin() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const user = await login(email, password);
      const dest =
        user.role === "manager" ? "/manager" : user.role === "resident" ? "/resident" : "/staff";
      navigate(dest, { replace: true });
    } catch (err) {
      setError(err.message || "Unable to sign in. Check your credentials.");
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (acct) => {
    setEmail(acct.email);
    setPassword(acct.pwd);
    setError("");
  };

  return (
    <div className="auth-page">
      <section className="auth-hero blueprint-grid">
        <div className="auth-hero-top">
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div className="brand-mark">
              <Icons.Logo size={22} />
            </div>
            <div>
              <div className="brand-name">FixSense</div>
              <div className="brand-tag">Apartment Intelligence</div>
            </div>
          </div>
          <span
            className="mono"
            style={{
              fontSize: 11,
              color: "#9AA5AE",
              padding: "5px 10px",
              border: "1px solid #2D3740",
              borderRadius: 999,
            }}
          >
            v1.0 · FastAPI + ML + PWA
          </span>
        </div>

        <div className="auth-hero-content">
          <div className="hero-eyebrow">
            <Icons.Sparkles size={13} />
            AI-Powered Maintenance Operations
          </div>
          <h1 className="hero-title">
            Stop triaging apartment tickets <span>by hand.</span>
          </h1>
          <p className="hero-desc">
            FixSense classifies every maintenance complaint with a trained Scikit-learn NLP pipeline,
            flags critical safety hazards, matches the right technician by workload & expertise, and
            uncovers recurring tower-wide defects before they escalate.
          </p>

          <div className="feature-pills">
            <div className="feature-pill">
              <div className="feature-pill-title">
                <span style={{ color: "#0F766E" }}><Icons.Brain size={16} /></span>
                TF-IDF · NB & SVM
              </div>
              <div className="feature-pill-desc">
                Real trained classifier with confidence routing for uncertain reports.
              </div>
            </div>
            <div className="feature-pill">
              <div className="feature-pill-title">
                <span style={{ color: "#D95D39" }}><Icons.Alert size={16} /></span>
                Hazard Urgency Engine
              </div>
              <div className="feature-pill-desc">
                Separate safety layer detects gas leaks, live wires, and active flooding.
              </div>
            </div>
            <div className="feature-pill">
              <div className="feature-pill-title">
                <span style={{ color: "#60A5FA" }}><Icons.Repeat size={16} /></span>
                7-Day Recurring Radar
              </div>
              <div className="feature-pill-desc">
                Cosine similarity clustering flags repeat block issues automatically.
              </div>
            </div>
            <div className="feature-pill">
              <div className="feature-pill-title">
                <span style={{ color: "#F59E0B" }}><Icons.Wrench size={16} /></span>
                Smart Staff Dispatch
              </div>
              <div className="feature-pill-desc">
                Ranks specialists by skill match, availability, and active task load.
              </div>
            </div>
          </div>
        </div>

        <div className="auth-hero-footer">
          <div>
            <div className="hero-stat-value">8</div>
            <div className="hero-stat-label">ML Categories</div>
          </div>
          <div>
            <div className="hero-stat-value">3</div>
            <div className="hero-stat-label">RBAC Portals</div>
          </div>
          <div>
            <div className="hero-stat-value">7-Day</div>
            <div className="hero-stat-label">Cluster Window</div>
          </div>
          <div>
            <div className="hero-stat-value">PWA</div>
            <div className="hero-stat-label">Offline Ready</div>
          </div>
        </div>
      </section>

      <section className="auth-panel canvas-grid">
        <div className="auth-card">
          <h2 className="auth-card-title">Sign in to FixSense</h2>
          <p className="auth-card-sub">
            Access your role-scoped apartment maintenance workspace.
          </p>

          {error && (
            <div className="alert alert-error" style={{ marginBottom: 16 }}>
              <Icons.Alert size={16} />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 15 }}>
            <div className="form-group">
              <label className="form-label" htmlFor="email">Email Address</label>
              <input
                id="email"
                className="input"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@fixsense.io"
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="password">Password</label>
              <input
                id="password"
                className="input"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting}
              style={{ marginTop: 6, width: "100%", padding: "12px 18px" }}
            >
              {submitting ? "Authenticating..." : "Enter Workspace"}
            </button>
          </form>

          {SHOW_DEMO && (
            <div className="demo-roles">
              <div className="demo-roles-label">Quick-fill Demo Credentials</div>
              <div className="demo-role-grid">
                {DEMO_ACCOUNTS.map((acct) => (
                  <button
                    key={acct.label}
                    type="button"
                    className="demo-role-btn"
                    onClick={() => fillDemo(acct)}
                  >
                    <div>{acct.label}</div>
                    <div style={{ fontSize: 10, fontWeight: 400, color: "var(--text-muted)", marginTop: 2 }}>
                      {acct.note}
                    </div>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
