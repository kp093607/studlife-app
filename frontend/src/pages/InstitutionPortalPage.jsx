import React, { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { Building2, Plus } from "lucide-react";
import apiClient, { extractErrorMessage } from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

export default function InstitutionPortalPage() {
  const dispatch = useDispatch();
  const user = useSelector((state) => state.auth.user);
  const [overview, setOverview] = useState(null);
  const [departments, setDepartments] = useState([]);
  const [courses, setCourses] = useState([]);
  const [deptForm, setDeptForm] = useState({ name: "", code: "" });
  const [courseForm, setCourseForm] = useState({ department: "", name: "", code: "", duration_semesters: 8 });

  const loadAll = async () => {
    try {
      const [oRes, dRes, cRes] = await Promise.all([
        apiClient.get("/institutions/overview/"),
        apiClient.get("/institutions/departments/"),
        apiClient.get("/institutions/courses/"),
      ]);
      setOverview(oRes.data);
      setDepartments(dRes.data.results || dRes.data || []);
      setCourses(cRes.data.results || cRes.data || []);
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const addDepartment = async (e) => {
    e.preventDefault();
    if (!overview?.institution?.id) return;
    await apiClient.post("/institutions/departments/", { ...deptForm, institution: overview.institution.id });
    setDeptForm({ name: "", code: "" });
    loadAll();
  };

  const addCourse = async (e) => {
    e.preventDefault();
    if (!overview?.institution?.id) return;
    await apiClient.post("/institutions/courses/", { ...courseForm, institution: overview.institution.id });
    setCourseForm({ department: "", name: "", code: "", duration_semesters: 8 });
    loadAll();
  };

  return (
    <div className="d-flex flex-column gap-4">
      <div className="sl-card d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div>
          <h1 className="h3 mb-0 d-flex align-items-center gap-2"><Building2 size={20} style={{ color: "var(--sl-teal)" }} /> Institution Portal</h1>
          <div className="small text-muted">{overview?.institution?.name || user?.institution_name || "Institution Management"}</div>
        </div>
        {overview && (
          <div className="d-flex flex-wrap gap-2">
            <span className="sl-badge-teal">Students: {overview.stats.students_count}</span>
            <span className="sl-badge-teal">Teachers: {overview.stats.teachers_count}</span>
            <span className="sl-badge-gold">Departments: {overview.stats.departments_count}</span>
          </div>
        )}
      </div>

      <div className="row g-3">
        <div className="col-md-6">
          <div className="sl-card h-100">
            <h2 className="h6 mb-2">Departments</h2>
            <form onSubmit={addDepartment} className="d-flex gap-2 mb-3">
              <input className="form-control form-control-sm" required placeholder="Department Name" value={deptForm.name} onChange={(e) => setDeptForm({ ...deptForm, name: e.target.value })} />
              <input className="form-control form-control-sm" style={{ maxWidth: 100 }} required placeholder="Code" value={deptForm.code} onChange={(e) => setDeptForm({ ...deptForm, code: e.target.value })} />
              <button type="submit" className="sl-btn-primary btn-sm"><Plus size={14} /></button>
            </form>
            {departments.map((d) => <div key={d.id} className="small py-1 border-bottom">{d.name} ({d.code})</div>)}
          </div>
        </div>

        <div className="col-md-6">
          <div className="sl-card h-100">
            <h2 className="h6 mb-2">Courses</h2>
            <form onSubmit={addCourse} className="row g-2 mb-3">
              <div className="col-4">
                <select className="form-select form-select-sm" required value={courseForm.department} onChange={(e) => setCourseForm({ ...courseForm, department: e.target.value })}>
                  <option value="">Dept...</option>
                  {departments.map((d) => <option key={d.id} value={d.id}>{d.code}</option>)}
                </select>
              </div>
              <div className="col-4"><input className="form-control form-control-sm" required placeholder="Course Name" value={courseForm.name} onChange={(e) => setCourseForm({ ...courseForm, name: e.target.value })} /></div>
              <div className="col-2"><input className="form-control form-control-sm" required placeholder="Code" value={courseForm.code} onChange={(e) => setCourseForm({ ...courseForm, code: e.target.value })} /></div>
              <div className="col-2"><button type="submit" className="sl-btn-primary btn-sm w-100">Add</button></div>
            </form>
            {courses.map((c) => <div key={c.id} className="small py-1 border-bottom">{c.name} ({c.code}) — {c.department_name}</div>)}
          </div>
        </div>
      </div>
    </div>
  );
}
