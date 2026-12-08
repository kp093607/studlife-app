import React, { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { Link, useNavigate } from "react-router-dom";
import { useI18n } from "../../hooks/useI18n";
import apiClient from "../../services/apiClient";
import { clearAuthError, registerUser } from "../../store/authSlice";

export default function RegisterPage() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { loading, error } = useSelector((state) => state.auth);
  const { t } = useI18n();

  const [institutions, setInstitutions] = useState([]);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    mobile_number: "",
    password: "",
    confirm_password: "",
    institution: "",
    institution_name: "",
    department_name: "",
    course_name: "",
    semester_number: "",
    interests_text: "",
  });
  const [localErr, setLocalErr] = useState("");

  useEffect(() => {
    apiClient
      .get("/institutions/institutions/")
      .then((res) => setInstitutions(res.data.results || res.data || []))
      .catch(() => {});
  }, []);

  const handleChange = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLocalErr("");
    dispatch(clearAuthError());
    if (form.password !== form.confirm_password) {
      setLocalErr("Passwords do not match.");
      return;
    }
    const payload = {
      full_name: form.full_name,
      email: form.email,
      mobile_number: form.mobile_number,
      password: form.password,
      confirm_password: form.confirm_password,
      institution: form.institution || null,
      institution_name: form.institution_name,
      department_name: form.department_name,
      course_name: form.course_name,
      semester_number: form.semester_number ? Number(form.semester_number) : null,
      academic_interests: form.interests_text
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean),
    };
    const action = await dispatch(registerUser(payload));
    if (registerUser.fulfilled.match(action)) {
      navigate("/dashboard");
    }
  };

  return (
    <div className="min-vh-100 d-flex align-items-center justify-content-center p-3" style={{ backgroundColor: "var(--sl-bg)" }}>
      <div className="sl-card p-4 p-md-5 w-100" style={{ maxWidth: 680 }}>
        <h1 className="h3 mb-1">{t("auth.registerTitle")}</h1>
        <p className="text-muted small mb-4">Everything you need for your academic journey in one workspace.</p>

        {(localErr || error) && <div className="alert alert-danger py-2 small">{localErr || error}</div>}

        <form onSubmit={handleSubmit} className="row g-3">
          <div className="col-md-6">
            <label className="form-label small fw-semibold">{t("auth.fullName")} *</label>
            <input type="text" className="form-control" required value={form.full_name} onChange={handleChange("full_name")} />
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-semibold">{t("auth.email")} *</label>
            <input type="email" className="form-control" required value={form.email} onChange={handleChange("email")} />
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-semibold">{t("auth.mobile")}</label>
            <input type="tel" className="form-control" value={form.mobile_number} onChange={handleChange("mobile_number")} placeholder="Optional" />
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-semibold">{t("auth.institution")}</label>
            {institutions.length > 0 ? (
              <select className="form-select" value={form.institution} onChange={handleChange("institution")}>
                <option value="">Other / Independent</option>
                {institutions.map((inst) => (
                  <option key={inst.id} value={inst.id}>
                    {inst.name}
                  </option>
                ))}
              </select>
            ) : (
              <input type="text" className="form-control" value={form.institution_name} onChange={handleChange("institution_name")} placeholder="College or University" />
            )}
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-semibold">{t("auth.department")}</label>
            <input type="text" className="form-control" value={form.department_name} onChange={handleChange("department_name")} placeholder="e.g. Computer Science" />
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-semibold">{t("auth.course")}</label>
            <input type="text" className="form-control" value={form.course_name} onChange={handleChange("course_name")} placeholder="e.g. B.Tech CSE" />
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-semibold">{t("auth.semester")}</label>
            <input type="number" min="1" max="12" className="form-control" value={form.semester_number} onChange={handleChange("semester_number")} placeholder="e.g. 5" />
          </div>
          <div className="col-12">
            <label className="form-label small fw-semibold">Academic interests (comma separated)</label>
            <input type="text" className="form-control" value={form.interests_text} onChange={handleChange("interests_text")} placeholder="Algorithms, Data Science, Cloud" />
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-semibold">{t("auth.password")} *</label>
            <input type="password" className="form-control" required minLength={8} value={form.password} onChange={handleChange("password")} />
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-semibold">Confirm password *</label>
            <input type="password" className="form-control" required minLength={8} value={form.confirm_password} onChange={handleChange("confirm_password")} />
          </div>
          <div className="col-12 mt-2">
            <button type="submit" className="sl-btn-primary w-100 py-2" disabled={loading}>
              {loading ? "Creating account..." : t("auth.createAccount")}
            </button>
          </div>
        </form>

        <div className="mt-4 pt-3 border-top text-center small text-muted">
          Already have an account?{" "}
          <Link to="/login" className="fw-semibold text-decoration-none" style={{ color: "var(--sl-teal)" }}>
            {t("auth.signIn")}
          </Link>
        </div>
      </div>
    </div>
  );
}
