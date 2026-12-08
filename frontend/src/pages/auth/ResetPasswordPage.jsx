import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import apiClient, { extractErrorMessage } from "../../services/apiClient";

export default function ResetPasswordPage() {
  const navigate = useNavigate();
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      const res = await apiClient.post("/auth/reset-password/", { token, new_password: newPassword });
      setMsg(res.data.detail);
      setTimeout(() => navigate("/login"), 1200);
    } catch (error) {
      setErr(extractErrorMessage(error));
    }
  };

  return (
    <div className="min-vh-100 d-flex align-items-center justify-content-center p-3" style={{ backgroundColor: "var(--sl-bg)" }}>
      <div className="sl-card p-4 p-md-5 w-100" style={{ maxWidth: 440 }}>
        <h1 className="h3 mb-2">Set a new password</h1>
        <p className="text-muted small mb-4">Paste the reset token from your email and choose a strong password.</p>
        {msg && <div className="alert alert-success small">{msg}</div>}
        {err && <div className="alert alert-danger small">{err}</div>}
        <form onSubmit={handleSubmit} className="d-flex flex-column gap-3">
          <input type="text" className="form-control" required placeholder="Reset token" value={token} onChange={(e) => setToken(e.target.value)} />
          <input type="password" className="form-control" required minLength={8} placeholder="New password (8+ chars)" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
          <button type="submit" className="sl-btn-primary">Update password</button>
        </form>
        <div className="mt-3 small">
          <Link to="/login" style={{ color: "var(--sl-teal)" }}>Back to sign in</Link>
        </div>
      </div>
    </div>
  );
}
