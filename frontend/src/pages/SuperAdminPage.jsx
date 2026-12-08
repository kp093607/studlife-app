import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { ShieldCheck } from "lucide-react";
import apiClient from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

export default function SuperAdminPage() {
  const dispatch = useDispatch();
  const [users, setUsers] = useState([]);
  const [reports, setReports] = useState([]);
  const [audits, setAudits] = useState([]);
  const [health, setHealth] = useState(null);

  const loadAll = async () => {
    const [uRes, rRes, aRes, hRes] = await Promise.all([
      apiClient.get("/auth/users/"),
      apiClient.get("/moderation/reports/"),
      apiClient.get("/audit-logs/"),
      apiClient.get("/common/health/"),
    ]);
    setUsers(uRes.data.results || uRes.data || []);
    setReports(rRes.data.results || rRes.data || []);
    setAudits(aRes.data.results || aRes.data || []);
    setHealth(hRes.data);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const resolveReport = async (id, status) => {
    await apiClient.post(`/moderation/reports/${id}/resolve/`, { status });
    dispatch(pushToast({ type: "success", message: `Report marked ${status}.` }));
    loadAll();
  };

  const toggleUserActive = async (u) => {
    await apiClient.patch(`/auth/users/${u.id}/`, { is_active: !u.is_active });
    loadAll();
  };

  return (
    <div className="d-flex flex-column gap-4">
      <div className="sl-card d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div>
          <h1 className="h3 mb-0 d-flex align-items-center gap-2"><ShieldCheck size={20} style={{ color: "var(--sl-teal)" }} /> Super Admin Console</h1>
          <div className="small text-muted">Platform users, content moderation, audit logs, and health monitoring.</div>
        </div>
        {health && <span className="sl-badge-teal">API: {health.status} • DB: {health.database}</span>}
      </div>

      <div className="sl-card">
        <h2 className="h5 mb-3">Platform Users ({users.length})</h2>
        <div className="table-responsive">
          <table className="table table-sm">
            <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Action</th></tr></thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td>{u.full_name}</td>
                  <td>{u.email}</td>
                  <td className="text-capitalize">{u.role}</td>
                  <td>{u.is_active ? "Active" : "Disabled"}</td>
                  <td><button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => toggleUserActive(u)}>{u.is_active ? "Disable" : "Enable"}</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="sl-card">
        <h2 className="h5 mb-3">Moderation Queue ({reports.length})</h2>
        {reports.map((r) => (
          <div key={r.id} className="sl-card-muted mb-2 py-2 px-3 small d-flex justify-content-between align-items-center">
            <div>
              <strong>{r.target_type}</strong> — {r.reason} ({r.status})
              <div className="text-muted">Reported by {r.reporter_email}</div>
            </div>
            {r.status === "open" && (
              <div className="d-flex gap-1">
                <button type="button" className="sl-btn-primary btn-sm py-0 px-2" onClick={() => resolveReport(r.id, "resolved_removed")}>Remove</button>
                <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => resolveReport(r.id, "dismissed")}>Dismiss</button>
              </div>
            )}
          </div>
        ))}
      </div>

      <div className="sl-card">
        <h2 className="h5 mb-3">Security &amp; Audit Logs</h2>
        <div className="table-responsive">
          <table className="table table-sm small">
            <thead><tr><th>Action</th><th>Actor</th><th>Status</th><th>Timestamp</th></tr></thead>
            <tbody>
              {audits.slice(0, 20).map((a) => (
                <tr key={a.id}>
                  <td>{a.action}</td>
                  <td>{a.actor_email || "anonymous"}</td>
                  <td>{a.status}</td>
                  <td>{new Date(a.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
