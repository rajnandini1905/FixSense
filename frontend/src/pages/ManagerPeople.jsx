import { useEffect, useState } from "react";
import { Icons } from "../components/Icons";
import Layout from "../components/Layout";
import Modal from "../components/Modal";
import { api } from "../services/api";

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

export default function ManagerPeople() {
  const [tab, setTab] = useState("blocks");
  const [blocks, setBlocks] = useState([]);
  const [residents, setResidents] = useState([]);
  const [staff, setStaff] = useState([]);
  const [loading, setLoading] = useState(true);
  const [modal, setModal] = useState(null); // "block" | "resident" | "staff"
  const [feedback, setFeedback] = useState({ type: "", msg: "" });

  const [blockForm, setBlockForm] = useState({ name: "", code: "", floors: 10, total_units: 40, description: "" });
  const [residentForm, setResidentForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    password: "",
    block_id: "",
    unit_number: "",
  });
  const [staffForm, setStaffForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    password: "",
    employee_code: "",
    primary_category: "Plumbing",
    max_active_tasks: 6,
    shift_label: "Day (08:00-17:00)",
  });

  const loadAll = async () => {
    setLoading(true);
    try {
      const [b, r, s] = await Promise.all([
        api.listBlocks(),
        api.listResidents(),
        api.listStaff(),
      ]);
      setBlocks(b);
      setResidents(r);
      setStaff(s);
      if (b.length && !residentForm.block_id) {
        setResidentForm((prev) => ({ ...prev, block_id: String(b[0].id) }));
      }
    } catch (err) {
      setFeedback({ type: "error", msg: err.message });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const submitBlock = async (e) => {
    e.preventDefault();
    try {
      await api.createBlock({
        ...blockForm,
        floors: Number(blockForm.floors),
        total_units: Number(blockForm.total_units),
      });
      setModal(null);
      setBlockForm({ name: "", code: "", floors: 10, total_units: 40, description: "" });
      setFeedback({ type: "success", msg: "Apartment block created successfully." });
      loadAll();
    } catch (err) {
      setFeedback({ type: "error", msg: err.message });
    }
  };

  const submitResident = async (e) => {
    e.preventDefault();
    try {
      await api.createResident({ ...residentForm, block_id: Number(residentForm.block_id) });
      setModal(null);
      setResidentForm({ full_name: "", email: "", phone: "", password: "", block_id: String(blocks[0]?.id || ""), unit_number: "" });
      setFeedback({ type: "success", msg: "Resident account created and assigned to block." });
      loadAll();
    } catch (err) {
      setFeedback({ type: "error", msg: err.message });
    }
  };

  const submitStaff = async (e) => {
    e.preventDefault();
    try {
      await api.createStaff({
        ...staffForm,
        max_active_tasks: Number(staffForm.max_active_tasks),
        expertise_categories: [staffForm.primary_category],
      });
      setModal(null);
      setStaffForm({
        full_name: "",
        email: "",
        phone: "",
        password: "",
        employee_code: "",
        primary_category: "Plumbing",
        max_active_tasks: 6,
        shift_label: "Day (08:00-17:00)",
      });
      setFeedback({ type: "success", msg: "Maintenance staff account created." });
      loadAll();
    } catch (err) {
      setFeedback({ type: "error", msg: err.message });
    }
  };

  const toggleAvailability = async (member) => {
    try {
      await api.updateStaff(member.id, { is_available: !member.is_available });
      loadAll();
    } catch (err) {
      setFeedback({ type: "error", msg: err.message });
    }
  };

  return (
    <Layout
      title="Blocks & People"
      subtitle="Manage apartment towers, resident accounts, and maintenance technicians"
      actions={
        <div style={{ display: "flex", gap: 8 }}>
          <button className="btn btn-secondary btn-sm" onClick={() => setModal("block")}>
            <Icons.Building size={15} /> Add Block
          </button>
          <button className="btn btn-secondary btn-sm" onClick={() => setModal("resident")}>
            <Icons.Plus size={15} /> Resident
          </button>
          <button className="btn btn-primary btn-sm" onClick={() => setModal("staff")}>
            <Icons.Plus size={15} /> Staff
          </button>
        </div>
      }
    >
      {feedback.msg && (
        <div
          className={`alert alert-${feedback.type === "error" ? "error" : "success"}`}
          style={{ marginBottom: 16, justifyContent: "space-between" }}
        >
          <span>{feedback.msg}</span>
          <button
            className="btn btn-ghost btn-sm"
            style={{ padding: "2px 8px" }}
            onClick={() => setFeedback({ type: "", msg: "" })}
          >
            Dismiss
          </button>
        </div>
      )}

      <div className="tabs">
        <button className={`tab-btn ${tab === "blocks" ? "active" : ""}`} onClick={() => setTab("blocks")}>
          Blocks ({blocks.length})
        </button>
        <button className={`tab-btn ${tab === "residents" ? "active" : ""}`} onClick={() => setTab("residents")}>
          Residents ({residents.length})
        </button>
        <button className={`tab-btn ${tab === "staff" ? "active" : ""}`} onClick={() => setTab("staff")}>
          Maintenance Staff ({staff.length})
        </button>
      </div>

      {loading ? (
        <div className="loading-center">
          <div className="spinner" />
        </div>
      ) : tab === "blocks" ? (
        <div className="grid-3">
          {blocks.map((b) => (
            <div className="card" key={b.id}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                <div>
                  <span className="mono" style={{ fontSize: 11, color: "var(--accent-signal)", fontWeight: 600 }}>
                    {b.code}
                  </span>
                  <h3 style={{ fontSize: 18, marginTop: 2 }}>{b.name}</h3>
                </div>
                <span className="badge badge-category">{b.floors} floors</span>
              </div>
              <p style={{ fontSize: 13, color: "var(--text-secondary)", margin: "10px 0 16px" }}>
                {b.description || "Residential apartment tower."}
              </p>
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(3, 1fr)",
                  gap: 10,
                  borderTop: "1px solid var(--border-subtle)",
                  paddingTop: 14,
                }}
              >
                <div>
                  <div className="mono" style={{ fontSize: 18, fontWeight: 700 }}>{b.resident_count}</div>
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>Residents</div>
                </div>
                <div>
                  <div className="mono" style={{ fontSize: 18, fontWeight: 700 }}>{b.open_complaint_count}</div>
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>Open</div>
                </div>
                <div>
                  <div className="mono" style={{ fontSize: 18, fontWeight: 700 }}>{b.total_units}</div>
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>Units</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : tab === "residents" ? (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Resident</th>
                <th>Email</th>
                <th>Block</th>
                <th>Unit</th>
                <th>Complaints</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {residents.map((r) => (
                <tr key={r.id}>
                  <td style={{ fontWeight: 600 }}>{r.full_name}</td>
                  <td className="mono" style={{ fontSize: 12.5 }}>{r.email}</td>
                  <td>{r.block_name}</td>
                  <td className="mono" style={{ fontWeight: 600 }}>{r.unit_number}</td>
                  <td className="mono">{r.complaint_count}</td>
                  <td>
                    <span className={`badge ${r.is_active ? "badge-resolved" : "badge-closed"}`}>
                      {r.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Technician</th>
                <th>Code</th>
                <th>Expertise</th>
                <th>Shift</th>
                <th>Tasks</th>
                <th>Availability</th>
              </tr>
            </thead>
            <tbody>
              {staff.map((s) => (
                <tr key={s.id}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{s.full_name}</div>
                    <div className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)" }}>{s.email}</div>
                  </td>
                  <td className="mono" style={{ fontWeight: 600 }}>{s.employee_code}</td>
                  <td>
                    <span className="badge badge-category">{s.primary_category}</span>
                  </td>
                  <td style={{ fontSize: 12.5, color: "var(--text-secondary)" }}>{s.shift_label}</td>
                  <td className="mono">
                    {s.active_task_count}/{s.max_active_tasks} active · {s.resolved_task_count} done
                  </td>
                  <td>
                    <button
                      className={`btn btn-sm ${s.is_available ? "btn-teal" : "btn-secondary"}`}
                      onClick={() => toggleAvailability(s)}
                    >
                      {s.is_available ? "Available" : "Mark Available"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {modal === "block" && (
        <Modal title="Add Apartment Block" subtitle="Create a new residential wing or tower" onClose={() => setModal(null)}>
          <form onSubmit={submitBlock} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="form-group">
              <label className="form-label">Block Name</label>
              <input className="input" required value={blockForm.name} onChange={(e) => setBlockForm({ ...blockForm, name: e.target.value })} placeholder="Horizon Tower D" />
            </div>
            <div className="grid-2" style={{ marginBottom: 0 }}>
              <div className="form-group">
                <label className="form-label">Block Code</label>
                <input className="input" required value={blockForm.code} onChange={(e) => setBlockForm({ ...blockForm, code: e.target.value })} placeholder="BLK-D" />
              </div>
              <div className="form-group">
                <label className="form-label">Floors</label>
                <input className="input" type="number" min="1" required value={blockForm.floors} onChange={(e) => setBlockForm({ ...blockForm, floors: e.target.value })} />
              </div>
            </div>
            <div className="form-group">
              <label className="form-label">Total Units</label>
              <input className="input" type="number" min="1" required value={blockForm.total_units} onChange={(e) => setBlockForm({ ...blockForm, total_units: e.target.value })} />
            </div>
            <div className="form-group">
              <label className="form-label">Description</label>
              <textarea className="textarea" style={{ minHeight: 72 }} value={blockForm.description} onChange={(e) => setBlockForm({ ...blockForm, description: e.target.value })} />
            </div>
            <button type="submit" className="btn btn-primary" style={{ marginTop: 6 }}>Create Block</button>
          </form>
        </Modal>
      )}

      {modal === "resident" && (
        <Modal title="Create Resident Account" subtitle="Manager-provisioned tenant access" onClose={() => setModal(null)}>
          <form onSubmit={submitResident} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="form-group">
              <label className="form-label">Full Name</label>
              <input className="input" required value={residentForm.full_name} onChange={(e) => setResidentForm({ ...residentForm, full_name: e.target.value })} />
            </div>
            <div className="form-group">
              <label className="form-label">Email</label>
              <input className="input" type="email" required value={residentForm.email} onChange={(e) => setResidentForm({ ...residentForm, email: e.target.value })} />
            </div>
            <div className="grid-2" style={{ marginBottom: 0 }}>
              <div className="form-group">
                <label className="form-label">Phone</label>
                <input className="input" value={residentForm.phone} onChange={(e) => setResidentForm({ ...residentForm, phone: e.target.value })} />
              </div>
              <div className="form-group">
                <label className="form-label">Temp Password</label>
                <input className="input" type="password" minLength={8} required value={residentForm.password} onChange={(e) => setResidentForm({ ...residentForm, password: e.target.value })} />
              </div>
            </div>
            <div className="grid-2" style={{ marginBottom: 0 }}>
              <div className="form-group">
                <label className="form-label">Apartment Block</label>
                <select className="select" required value={residentForm.block_id} onChange={(e) => setResidentForm({ ...residentForm, block_id: e.target.value })}>
                  {blocks.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Unit Number</label>
                <input className="input" required value={residentForm.unit_number} onChange={(e) => setResidentForm({ ...residentForm, unit_number: e.target.value })} placeholder="A-304" />
              </div>
            </div>
            <button type="submit" className="btn btn-primary" style={{ marginTop: 6 }}>Create Resident</button>
          </form>
        </Modal>
      )}

      {modal === "staff" && (
        <Modal title="Create Maintenance Staff" subtitle="Register a technician for smart assignment" onClose={() => setModal(null)}>
          <form onSubmit={submitStaff} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="form-group">
              <label className="form-label">Full Name</label>
              <input className="input" required value={staffForm.full_name} onChange={(e) => setStaffForm({ ...staffForm, full_name: e.target.value })} />
            </div>
            <div className="grid-2" style={{ marginBottom: 0 }}>
              <div className="form-group">
                <label className="form-label">Email</label>
                <input className="input" type="email" required value={staffForm.email} onChange={(e) => setStaffForm({ ...staffForm, email: e.target.value })} />
              </div>
              <div className="form-group">
                <label className="form-label">Employee Code</label>
                <input className="input" required value={staffForm.employee_code} onChange={(e) => setStaffForm({ ...staffForm, employee_code: e.target.value })} placeholder="EMP-107" />
              </div>
            </div>
            <div className="grid-2" style={{ marginBottom: 0 }}>
              <div className="form-group">
                <label className="form-label">Primary Category</label>
                <select className="select" value={staffForm.primary_category} onChange={(e) => setStaffForm({ ...staffForm, primary_category: e.target.value })}>
                  {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Max Active Tasks</label>
                <input className="input" type="number" min="1" max="50" value={staffForm.max_active_tasks} onChange={(e) => setStaffForm({ ...staffForm, max_active_tasks: e.target.value })} />
              </div>
            </div>
            <div className="grid-2" style={{ marginBottom: 0 }}>
              <div className="form-group">
                <label className="form-label">Shift</label>
                <input className="input" value={staffForm.shift_label} onChange={(e) => setStaffForm({ ...staffForm, shift_label: e.target.value })} />
              </div>
              <div className="form-group">
                <label className="form-label">Temp Password</label>
                <input className="input" type="password" minLength={8} required value={staffForm.password} onChange={(e) => setStaffForm({ ...staffForm, password: e.target.value })} />
              </div>
            </div>
            <button type="submit" className="btn btn-primary" style={{ marginTop: 6 }}>Create Staff Member</button>
          </form>
        </Modal>
      )}
    </Layout>
  );
}
