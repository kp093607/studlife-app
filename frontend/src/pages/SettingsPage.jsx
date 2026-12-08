import React, { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { Download, HelpCircle, Settings } from "lucide-react";
import apiClient, { extractErrorMessage } from "../services/apiClient";
import { updateProfile } from "../store/authSlice";
import { pushToast, setHighContrast, setLanguage, setReducedMotion, setTheme } from "../store/uiSlice";

export default function SettingsPage() {
  const dispatch = useDispatch();
  const user = useSelector((state) => state.auth.user);
  const { theme, language, reducedMotion, highContrast } = useSelector((state) => state.ui);

  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || "",
    mobile_number: user?.mobile_number || "",
    department_name: user?.department_name || "",
    course_name: user?.course_name || "",
    semester_number: user?.semester_number || 1,
    daily_study_goal_minutes: user?.daily_study_goal_minutes || 120,
    privacy_profile_visible: user?.privacy_profile_visible ?? true,
  });
  const [passwords, setPasswords] = useState({ current_password: "", new_password: "" });
  const [sessions, setSessions] = useState([]);
  const [feedback, setFeedback] = useState({ category: "general", subject: "", message: "" });

  useEffect(() => {
    apiClient.get("/auth/sessions/").then((r) => setSessions(r.data || [])).catch(() => {});
  }, []);

  const saveProfile = async (e) => {
    e.preventDefault();
    await dispatch(
      updateProfile({
        ...profileForm,
        preferred_language: language,
        theme_preference: theme,
        accessibility_reduced_motion: reducedMotion,
        accessibility_high_contrast: highContrast,
      })
    );
    dispatch(pushToast({ type: "success", message: "Settings & profile updated." }));
  };

  const changePassword = async (e) => {
    e.preventDefault();
    try {
      await apiClient.post("/auth/change-password/", passwords);
      setPasswords({ current_password: "", new_password: "" });
      dispatch(pushToast({ type: "success", message: "Password updated." }));
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const exportMyData = async () => {
    const res = await apiClient.get("/auth/export-data/");
    const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "studlife-data-export.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const submitFeedback = async (e) => {
    e.preventDefault();
    await apiClient.post("/auth/feedback/", feedback);
    setFeedback({ category: "general", subject: "", message: "" });
    dispatch(pushToast({ type: "success", message: "Feedback submitted. Thank you!" }));
  };

  return (
    <div className="d-flex flex-column gap-4">
      <div className="sl-card">
        <h1 className="h3 mb-1 d-flex align-items-center gap-2"><Settings size={20} style={{ color: "var(--sl-teal)" }} /> Settings, Accessibility &amp; Privacy</h1>
        <p className="text-muted small mb-0">Manage your academic profile, appearance, Tamil/English language, sessions, and data privacy.</p>
      </div>

      <div className="row g-3">
        <div className="col-lg-6">
          <form onSubmit={saveProfile} className="sl-card d-flex flex-column gap-3">
            <h2 className="h5 mb-0">Profile &amp; Preferences</h2>
            <input className="form-control form-control-sm" value={profileForm.full_name} onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })} placeholder="Full Name" />
            <div className="row g-2">
              <div className="col-6"><input className="form-control form-control-sm" value={profileForm.department_name} onChange={(e) => setProfileForm({ ...profileForm, department_name: e.target.value })} placeholder="Department" /></div>
              <div className="col-6"><input className="form-control form-control-sm" value={profileForm.course_name} onChange={(e) => setProfileForm({ ...profileForm, course_name: e.target.value })} placeholder="Course" /></div>
            </div>
            <div className="row g-2">
              <div className="col-6">
                <label className="small text-muted">Theme</label>
                <select className="form-select form-select-sm" value={theme} onChange={(e) => dispatch(setTheme(e.target.value))}>
                  <option value="light">Warm Ivory (Light)</option>
                  <option value="dark">Deep Navy (Dark)</option>
                </select>
              </div>
              <div className="col-6">
                <label className="small text-muted">Interface Language</label>
                <select className="form-select form-select-sm" value={language} onChange={(e) => dispatch(setLanguage(e.target.value))}>
                  <option value="en">English</option>
                  <option value="ta">தமிழ் (Tamil)</option>
                </select>
              </div>
            </div>
            <label className="small"><input type="checkbox" className="form-check-input me-2" checked={reducedMotion} onChange={(e) => dispatch(setReducedMotion(e.target.checked))} /> Reduce motion animations</label>
            <label className="small"><input type="checkbox" className="form-check-input me-2" checked={highContrast} onChange={(e) => dispatch(setHighContrast(e.target.checked))} /> High-contrast borders</label>
            <label className="small"><input type="checkbox" className="form-check-input me-2" checked={profileForm.privacy_profile_visible} onChange={(e) => setProfileForm({ ...profileForm, privacy_profile_visible: e.target.checked })} /> Allow peers in shared groups to see academic profile</label>
            <button type="submit" className="sl-btn-primary btn-sm align-self-start">Save Changes</button>
          </form>
        </div>

        <div className="col-lg-6 d-flex flex-column gap-3">
          <form onSubmit={changePassword} className="sl-card d-flex flex-column gap-2">
            <h2 className="h6 mb-1">Change Password</h2>
            <input type="password" className="form-control form-control-sm" required placeholder="Current password" value={passwords.current_password} onChange={(e) => setPasswords({ ...passwords, current_password: e.target.value })} />
            <input type="password" className="form-control form-control-sm" required minLength={8} placeholder="New password (8+ chars)" value={passwords.new_password} onChange={(e) => setPasswords({ ...passwords, new_password: e.target.value })} />
            <button type="submit" className="sl-btn-outline btn-sm align-self-start">Update Password</button>
          </form>

          <div className="sl-card">
            <h2 className="h6 mb-2">Data Export &amp; Account Privacy</h2>
            <div className="d-flex flex-wrap gap-2">
              <button type="button" className="sl-btn-primary btn-sm" onClick={exportMyData}><Download size={14} /> Export My Data (JSON)</button>
              <button
                type="button"
                className="btn btn-outline-danger btn-sm"
                onClick={async () => {
                  const res = await apiClient.post("/auth/delete-request/");
                  dispatch(pushToast({ type: "info", message: res.data.detail }));
                }}
              >
                Request Account Deletion
              </button>
            </div>
            <div className="small text-muted mt-3">Active Sessions: {sessions.length}</div>
          </div>
        </div>
      </div>

      <div className="sl-card">
        <h2 className="h5 mb-2 d-flex align-items-center gap-2"><HelpCircle size={18} style={{ color: "var(--sl-teal)" }} /> Help Centre &amp; Feedback</h2>
        <form onSubmit={submitFeedback} className="row g-2">
          <div className="col-md-4"><input className="form-control form-control-sm" required placeholder="Subject" value={feedback.subject} onChange={(e) => setFeedback({ ...feedback, subject: e.target.value })} /></div>
          <div className="col-md-6"><input className="form-control form-control-sm" required placeholder="Describe your feedback or issue..." value={feedback.message} onChange={(e) => setFeedback({ ...feedback, message: e.target.value })} /></div>
          <div className="col-md-2"><button type="submit" className="sl-btn-primary btn-sm w-100">Send</button></div>
        </form>
      </div>
    </div>
  );
}
