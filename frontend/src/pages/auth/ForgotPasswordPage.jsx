import React, { useState } from "react";
import { Link } from "react-router-dom";
import apiClient, { extractErrorMessage } from "../../services/apiClient";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");
    try {
      const res = await apiClient.post("/auth/forgot-password/", { email });
      setMessage(res.data.detail);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-vh-100 d-flex align-items-center justify-content-center p-3" style={{ backgroundColor: "var(--sl-bg)" }}>
      <div className="sl-card p-4 p-md-5 w-100" style={{ maxWidth: 440 }}>
        <h1 className="h3 mb-2">Recover your password</h1>
        <p className="text-muted small mb-4">Enter your registered email to receive a reset token.</p>
        {message && <div className="alert alert-success small">{message}</div>}
        {error && <div className="alert alert-danger small">{error}</div>}
        <form onSubmit={handleSubmit} className="d-flex flex-column gap-3">
          <input type="email" className="form-control" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="student@college.edu" />
          <button type="submit" className="sl-btn-primary" disabled={loading}>
            {loading ? "Sending..." : "Send reset instructions"}
          </button>
        </form>
        <div className="mt-3 d-flex justify-content-between small">
          <Link to="/reset-password" style={{ color: "var(--sl-teal)" }}>Have a token? Reset password</Link>
          <Link to="/login" style={{ color: "var(--sl-text-muted)" }}>Back to login</Link>
        </div>
      </div>
    </div>
  );
}
