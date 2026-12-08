import React, { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { Link, useNavigate } from "react-router-dom";
import { Moon, Sun } from "lucide-react";
import { useI18n } from "../../hooks/useI18n";
import { clearAuthError, loginUser } from "../../store/authSlice";
import { toggleTheme } from "../../store/uiSlice";

export default function LoginPage() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { loading, error } = useSelector((state) => state.auth);
  const theme = useSelector((state) => state.ui.theme);
  const { t } = useI18n();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    dispatch(clearAuthError());
    const action = await dispatch(loginUser({ email, password }));
    if (loginUser.fulfilled.match(action)) {
      const user = action.payload;
      navigate(user.is_profile_completed ? "/dashboard" : "/profile-setup");
    }
  };

  return (
    <div className="min-vh-100 d-flex align-items-center justify-content-center p-3" style={{ backgroundColor: "var(--sl-bg)" }}>
      <div className="sl-card p-4 p-md-5 w-100" style={{ maxWidth: 460 }}>
        <div className="d-flex justify-content-between align-items-center mb-4">
          <div>
            <h1 className="h3 mb-1">{t("auth.loginTitle")}</h1>
            <p className="text-muted small mb-0">{t("brand.tagline")}</p>
          </div>
          <button type="button" className="sl-btn-outline py-1 px-2" onClick={() => dispatch(toggleTheme())} aria-label="Toggle theme">
            {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
          </button>
        </div>

        {error && <div className="alert alert-danger py-2 small">{error}</div>}

        <form onSubmit={handleSubmit} className="d-flex flex-column gap-3">
          <div>
            <label className="form-label small fw-semibold">{t("auth.email")}</label>
            <input
              type="email"
              className="form-control"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="student@college.edu"
            />
          </div>
          <div>
            <div className="d-flex justify-content-between">
              <label className="form-label small fw-semibold">{t("auth.password")}</label>
              <Link to="/forgot-password" className="small text-decoration-none" style={{ color: "var(--sl-teal)" }}>
                Forgot password?
              </Link>
            </div>
            <input
              type="password"
              className="form-control"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
            />
          </div>

          <button type="submit" className="sl-btn-primary w-100 py-2" disabled={loading}>
            {loading ? "Signing in..." : t("auth.signIn")}
          </button>
        </form>

        <div className="mt-4 pt-3 border-top text-center small text-muted">
          New to STUDLIFE?{" "}
          <Link to="/register" className="fw-semibold text-decoration-none" style={{ color: "var(--sl-teal)" }}>
            Create a student account
          </Link>
        </div>
      </div>
    </div>
  );
}
