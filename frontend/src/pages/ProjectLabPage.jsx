import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Compass, Plus } from "lucide-react";
import apiClient, { extractErrorMessage } from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

const REPORT_SECTION_KEYS = [
  "abstract", "introduction", "problem_statement", "objectives",
  "existing_system", "proposed_system", "methodology", "results",
  "conclusion", "references",
];

export default function ProjectLabPage() {
  const dispatch = useDispatch();
  const [projects, setProjects] = useState([]);
  const [active, setActive] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [milestones, setMilestones] = useState([]);
  const [comments, setComments] = useState([]);
  const [createTitle, setCreateTitle] = useState("");
  const [createSubject, setCreateSubject] = useState("");
  const [newTask, setNewTask] = useState("");
  const [newMilestone, setNewMilestone] = useState("");
  const [newComment, setNewComment] = useState("");
  const [memberEmail, setMemberEmail] = useState("");

  const loadProjects = async () => {
    const res = await apiClient.get("/projects/");
    const list = res.data.results || res.data || [];
    setProjects(list);
    if (list.length && !active) setActive(list[0]);
  };

  const loadSubItems = async (projId) => {
    if (!projId) return;
    const [tRes, mRes, cRes] = await Promise.all([
      apiClient.get(`/projects/${projId}/tasks/`),
      apiClient.get(`/projects/${projId}/milestones/`),
      apiClient.get(`/projects/${projId}/comments/`),
    ]);
    setTasks(tRes.data || []);
    setMilestones(mRes.data || []);
    setComments(cRes.data || []);
  };

  useEffect(() => {
    loadProjects();
  }, []);

  useEffect(() => {
    if (active) loadSubItems(active.id);
  }, [active?.id]);

  const createProject = async (e) => {
    e.preventDefault();
    const res = await apiClient.post("/projects/", { title: createTitle, subject_name: createSubject });
    setProjects([res.data, ...projects]);
    setActive(res.data);
    setCreateTitle("");
    setCreateSubject("");
  };

  const saveReport = async () => {
    if (!active) return;
    const res = await apiClient.patch(`/projects/${active.id}/`, {
      problem_statement: active.problem_statement,
      objectives: active.objectives,
      methodology: active.methodology,
      github_url: active.github_url,
      status: active.status,
      report_sections: active.report_sections,
    });
    setActive(res.data);
    dispatch(pushToast({ type: "success", message: "Project & report sections saved." }));
  };

  const addMember = async (e) => {
    e.preventDefault();
    try {
      await apiClient.post(`/projects/${active.id}/members/`, { email: memberEmail });
      setMemberEmail("");
      dispatch(pushToast({ type: "success", message: "Team member added." }));
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  return (
    <div className="row g-3">
      <div className="col-lg-4">
        <div className="sl-card d-flex flex-column gap-3">
          <h1 className="h5 mb-0 d-flex align-items-center gap-2"><Compass size={18} style={{ color: "var(--sl-teal)" }} /> Project Lab</h1>
          <form onSubmit={createProject} className="d-flex flex-column gap-2">
            <input className="form-control form-control-sm" required placeholder="Project title" value={createTitle} onChange={(e) => setCreateTitle(e.target.value)} />
            <div className="d-flex gap-2">
              <input className="form-control form-control-sm" placeholder="Subject" value={createSubject} onChange={(e) => setCreateSubject(e.target.value)} />
              <button type="submit" className="sl-btn-primary btn-sm text-nowrap"><Plus size={14} /> New</button>
            </div>
          </form>
          <div className="d-flex flex-column gap-2">
            {projects.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => setActive(p)}
                className="btn btn-sm text-start p-2 border"
                style={{
                  backgroundColor: active?.id === p.id ? "var(--sl-teal-soft)" : "var(--sl-surface-muted)",
                  color: "var(--sl-text)",
                }}
              >
                <div className="d-flex justify-content-between">
                  <span className="fw-semibold">{p.title}</span>
                  <span className="sl-badge-teal">{p.progress_percent}%</span>
                </div>
                <div className="text-muted text-capitalize" style={{ fontSize: "0.74rem" }}>{p.status.replace("_", " ")}</div>
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="col-lg-8">
        {!active ? (
          <div className="sl-card text-center py-5 text-muted">Create or select an academic project.</div>
        ) : (
          <div className="sl-card d-flex flex-column gap-3">
            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 border-bottom pb-2">
              <div>
                <h2 className="h5 mb-0">{active.title}</h2>
                <div className="small text-muted">Progress: {active.progress_percent}%</div>
              </div>
              <div className="d-flex gap-2">
                <select className="form-select form-select-sm" value={active.status} onChange={(e) => setActive({ ...active, status: e.target.value })}>
                  <option value="planning">Planning</option>
                  <option value="in_progress">In Progress</option>
                  <option value="review">Under Review</option>
                  <option value="submitted">Submitted</option>
                </select>
                <button type="button" className="sl-btn-primary btn-sm" onClick={saveReport}>Save</button>
              </div>
            </div>

            <div className="row g-2">
              <div className="col-md-6">
                <input className="form-control form-control-sm" placeholder="GitHub Repository URL" value={active.github_url || ""} onChange={(e) => setActive({ ...active, github_url: e.target.value })} />
              </div>
              <div className="col-md-6">
                <form onSubmit={addMember} className="d-flex gap-1">
                  <input className="form-control form-control-sm" type="email" placeholder="Invite teammate email" value={memberEmail} onChange={(e) => setMemberEmail(e.target.value)} />
                  <button type="submit" className="sl-btn-outline btn-sm">Add</button>
                </form>
              </div>
            </div>

            <div className="row g-3">
              <div className="col-md-6">
                <h3 className="h6">Tasks</h3>
                <div className="d-flex gap-1 mb-2">
                  <input className="form-control form-control-sm" placeholder="New task..." value={newTask} onChange={(e) => setNewTask(e.target.value)} />
                  <button type="button" className="sl-btn-outline btn-sm" onClick={async () => { if (!newTask.trim()) return; await apiClient.post(`/projects/${active.id}/tasks/`, { title: newTask }); setNewTask(""); loadSubItems(active.id); loadProjects(); }}>Add</button>
                </div>
                {tasks.map((t) => (
                  <div key={t.id} className="small py-1 border-bottom d-flex justify-content-between">
                    <span>{t.title}</span>
                    <button type="button" className="btn btn-link btn-sm p-0" onClick={async () => { await apiClient.patch(`/projects/${active.id}/tasks/`, { id: t.id, status: t.status === "done" ? "todo" : "done" }); loadSubItems(active.id); loadProjects(); }}>
                      {t.status}
                    </button>
                  </div>
                ))}
              </div>
              <div className="col-md-6">
                <h3 className="h6">Milestones</h3>
                <div className="d-flex gap-1 mb-2">
                  <input className="form-control form-control-sm" placeholder="New milestone..." value={newMilestone} onChange={(e) => setNewMilestone(e.target.value)} />
                  <button type="button" className="sl-btn-outline btn-sm" onClick={async () => { if (!newMilestone.trim()) return; await apiClient.post(`/projects/${active.id}/milestones/`, { title: newMilestone }); setNewMilestone(""); loadSubItems(active.id); }}>Add</button>
                </div>
                {milestones.map((m) => (
                  <div key={m.id} className="small py-1 border-bottom d-flex justify-content-between">
                    <span>{m.title}</span>
                    <button type="button" className="btn btn-link btn-sm p-0" onClick={async () => { await apiClient.patch(`/projects/${active.id}/milestones/`, { id: m.id, is_completed: !m.is_completed }); loadSubItems(active.id); loadProjects(); }}>
                      {m.is_completed ? "Completed" : "Mark done"}
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <div className="pt-2 border-top">
              <h3 className="h6 mb-2">Structured Academic Report Template</h3>
              <div className="row g-2">
                {REPORT_SECTION_KEYS.map((key) => (
                  <div className="col-md-6" key={key}>
                    <label className="form-label small text-capitalize mb-1">{key.replace("_", " ")}</label>
                    <textarea
                      className="form-control form-control-sm"
                      rows={2}
                      value={(active.report_sections && active.report_sections[key]) || ""}
                      onChange={(e) => setActive({ ...active, report_sections: { ...(active.report_sections || {}), [key]: e.target.value } })}
                    />
                  </div>
                ))}
              </div>
            </div>

            <div className="pt-2 border-top">
              <h3 className="h6 mb-2">Mentor &amp; Team Comments</h3>
              <div className="d-flex gap-2 mb-2">
                <input className="form-control form-control-sm" placeholder="Add feedback or comment..." value={newComment} onChange={(e) => setNewComment(e.target.value)} />
                <button type="button" className="sl-btn-outline btn-sm" onClick={async () => { if (!newComment.trim()) return; await apiClient.post(`/projects/${active.id}/comments/`, { body: newComment }); setNewComment(""); loadSubItems(active.id); }}>Post</button>
              </div>
              {comments.map((c) => <div key={c.id} className="small py-1 border-bottom"><strong>{c.author_name}:</strong> {c.body}</div>)}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
