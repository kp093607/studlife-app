import React, { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { useNavigate } from "react-router-dom";
import { updateProfile } from "../../store/authSlice";

export default function ProfileSetupPage() {
  const user = useSelector((state) => state.auth.user);
  const dispatch = useDispatch();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    institution_name: user?.institution_name || "",
    department_name: user?.department_name || "",
    course_name: user?.course_name || "",
    semester_number: user?.semester_number || 1,
    daily_study_goal_minutes: user?.daily_study_goal_minutes || 120,
    bio: user?.bio || "",
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    await dispatch(updateProfile(form));
    navigate("/dashboard");
  };

  return (
    <div className="sl-card mx-auto" style={{ maxWidth: 640 }}>
      <h1 className="h3 mb-1">Complete your academic profile</h1>
      <p className="text-muted small mb-4">Personalize your timetable, library filters, and study goals.</p>
      <form onSubmit={handleSubmit} className="row g-3">
        <div className="col-md-6">
          <label className="form-label small fw-semibold">Institution</label>
          <input className="form-control" value={form.institution_name} onChange={(e) => setForm({ ...form, institution_name: e.target.value })} />
        </div>
        <div className="col-md-6">
          <label className="form-label small fw-semibold">Department</label>
          <input className="form-control" required value={form.department_name} onChange={(e) => setForm({ ...form, department_name: e.target.value })} />
        </div>
        <div className="col-md-6">
          <label className="form-label small fw-semibold">Course / Degree</label>
          <input className="form-control" required value={form.course_name} onChange={(e) => setForm({ ...form, course_name: e.target.value })} />
        </div>
        <div className="col-md-3">
          <label className="form-label small fw-semibold">Semester</label>
          <input type="number" min="1" max="12" className="form-control" value={form.semester_number} onChange={(e) => setForm({ ...form, semester_number: Number(e.target.value) })} />
        </div>
        <div className="col-md-3">
          <label className="form-label small fw-semibold">Daily goal (min)</label>
          <input type="number" min="15" max="720" className="form-control" value={form.daily_study_goal_minutes} onChange={(e) => setForm({ ...form, daily_study_goal_minutes: Number(e.target.value) })} />
        </div>
        <div className="col-12">
          <label className="form-label small fw-semibold">Bio / Learning Goals</label>
          <textarea className="form-control" rows={3} value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} />
        </div>
        <div className="col-12 d-flex gap-2">
          <button type="submit" className="sl-btn-primary">Save &amp; Continue to Dashboard</button>
        </div>
      </form>
    </div>
  );
}
