import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Bookmark, Briefcase, Code2, Download, Plus } from "lucide-react";
import apiClient, { extractErrorMessage } from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

export default function CareerHubPage() {
  const dispatch = useDispatch();
  const [tab, setTab] = useState("resume"); // resume | interview | aptitude | coding | jobs

  // Resume Builder
  const [resumes, setResumes] = useState([]);
  const [activeResume, setActiveResume] = useState(null);

  // Interview
  const [interviews, setInterviews] = useState([]);

  // Aptitude
  const [aptitudeQs, setAptitudeQs] = useState([]);
  const [aptAnswers, setAptAnswers] = useState({});
  const [aptResult, setAptResult] = useState(null);

  // Coding
  const [challenges, setChallenges] = useState([]);
  const [activeChallenge, setActiveChallenge] = useState(null);
  const [codeDraft, setCodeDraft] = useState("");
  const [codeFeedback, setCodeFeedback] = useState(null);

  // Jobs
  const [opportunities, setOpportunities] = useState([]);
  const [applications, setApplications] = useState([]);
  const [appForm, setAppForm] = useState({ company_name: "", role_title: "", status: "applied", notes: "" });

  const loadAll = async () => {
    const [rRes, iRes, aRes, cRes, oRes, apRes] = await Promise.all([
      apiClient.get("/career/resumes/"),
      apiClient.get("/career/interview/"),
      apiClient.get("/career/aptitude/"),
      apiClient.get("/career/coding/"),
      apiClient.get("/career/opportunities/"),
      apiClient.get("/career/applications/"),
    ]);
    const rList = rRes.data.results || rRes.data || [];
    setResumes(rList);
    if (rList.length && !activeResume) setActiveResume(rList[0]);
    setInterviews(iRes.data.results || iRes.data || []);
    setAptitudeQs(aRes.data.results || aRes.data || []);
    const cList = cRes.data.results || cRes.data || [];
    setChallenges(cList);
    if (cList.length && !activeChallenge) setActiveChallenge(cList[0]);
    setOpportunities(oRes.data.results || oRes.data || []);
    setApplications(apRes.data.results || apRes.data || []);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const createResume = async () => {
    const res = await apiClient.post("/career/resumes/", {
      title: `My Resume ${resumes.length + 1}`,
      template_name: "academic_navy",
      contact_details: { full_name: "", email: "", phone: "", location: "" },
      summary: "",
      skills: ["Python", "JavaScript", "SQL"],
      education: [{ degree: "B.Tech CSE", institution: "College", year: "2027" }],
      projects: [{ name: "STUDLIFE Project", description: "Built full-stack web platform." }],
      experience: [],
      certifications: [],
    });
    setResumes([res.data, ...resumes]);
    setActiveResume(res.data);
  };

  const saveResume = async () => {
    if (!activeResume) return;
    const res = await apiClient.patch(`/career/resumes/${activeResume.id}/`, activeResume);
    setActiveResume(res.data);
    dispatch(pushToast({ type: "success", message: "Resume saved." }));
  };

  const exportResumePdf = async () => {
    if (!activeResume) return;
    await saveResume();
    const res = await apiClient.get(`/career/resumes/${activeResume.id}/export_pdf/`, { responseType: "blob" });
    const url = window.URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${activeResume.title || "resume"}.pdf`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const submitAptitude = async () => {
    const answers = Object.entries(aptAnswers).map(([question_id, selected_index]) => ({ question_id, selected_index }));
    if (!answers.length) return;
    const res = await apiClient.post("/career/aptitude/submit_practice/", { area: "quantitative", answers });
    setAptResult(res.data);
  };

  const submitCoding = async () => {
    if (!activeChallenge || !codeDraft.trim()) return;
    try {
      const res = await apiClient.post(`/career/coding/${activeChallenge.id}/submit_solution/`, {
        language: "python",
        submitted_solution: codeDraft,
      });
      setCodeFeedback(res.data);
      dispatch(pushToast({ type: "success", message: "Solution recorded & compared with reference approach." }));
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const addApplication = async (e) => {
    e.preventDefault();
    await apiClient.post("/career/applications/", appForm);
    setAppForm({ company_name: "", role_title: "", status: "applied", notes: "" });
    loadAll();
  };

  return (
    <div className="d-flex flex-column gap-3">
      <div className="sl-card d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div>
          <h1 className="h3 mb-0 d-flex align-items-center gap-2"><Briefcase size={20} style={{ color: "var(--sl-teal)" }} /> Career Hub</h1>
          <p className="text-muted small mb-0">Resume builder, interview prep, aptitude practice, coding challenges, and application tracker.</p>
        </div>
        <div className="d-flex flex-wrap gap-2">
          <button type="button" className={tab === "resume" ? "sl-btn-primary btn-sm" : "sl-btn-outline btn-sm"} onClick={() => setTab("resume")}>Resume Builder</button>
          <button type="button" className={tab === "interview" ? "sl-btn-primary btn-sm" : "sl-btn-outline btn-sm"} onClick={() => setTab("interview")}>Interview Prep</button>
          <button type="button" className={tab === "aptitude" ? "sl-btn-primary btn-sm" : "sl-btn-outline btn-sm"} onClick={() => setTab("aptitude")}>Aptitude</button>
          <button type="button" className={tab === "coding" ? "sl-btn-primary btn-sm" : "sl-btn-outline btn-sm"} onClick={() => setTab("coding")}>Coding Practice</button>
          <button type="button" className={tab === "jobs" ? "sl-btn-primary btn-sm" : "sl-btn-outline btn-sm"} onClick={() => setTab("jobs")}>Job Tracker</button>
        </div>
      </div>

      {tab === "resume" && (
        <div className="row g-3">
          <div className="col-lg-4">
            <div className="sl-card d-flex flex-column gap-2">
              <div className="d-flex justify-content-between align-items-center">
                <h2 className="h6 mb-0">Resumes</h2>
                <button type="button" className="sl-btn-primary btn-sm" onClick={createResume}><Plus size={14} /> New</button>
              </div>
              {resumes.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => setActiveResume(r)}
                  className="btn btn-sm text-start p-2 border"
                  style={{ backgroundColor: activeResume?.id === r.id ? "var(--sl-teal-soft)" : "var(--sl-surface-muted)", color: "var(--sl-text)" }}
                >
                  {r.title}
                </button>
              ))}
            </div>
          </div>
          <div className="col-lg-8">
            {!activeResume ? (
              <div className="sl-card text-center py-5 text-muted">Click &ldquo;New&rdquo; to create your first resume.</div>
            ) : (
              <div className="sl-card d-flex flex-column gap-3">
                <div className="d-flex justify-content-between align-items-center">
                  <input className="form-control form-control-sm fw-semibold w-auto" value={activeResume.title} onChange={(e) => setActiveResume({ ...activeResume, title: e.target.value })} />
                  <div className="d-flex gap-2">
                    <button type="button" className="sl-btn-outline btn-sm" onClick={saveResume}>Save</button>
                    <button type="button" className="sl-btn-primary btn-sm" onClick={exportResumePdf}><Download size={14} /> Export PDF</button>
                  </div>
                </div>
                <div className="row g-2">
                  <div className="col-md-6"><input className="form-control form-control-sm" placeholder="Full Name" value={activeResume.contact_details?.full_name || ""} onChange={(e) => setActiveResume({ ...activeResume, contact_details: { ...activeResume.contact_details, full_name: e.target.value } })} /></div>
                  <div className="col-md-6"><input className="form-control form-control-sm" placeholder="Email" value={activeResume.contact_details?.email || ""} onChange={(e) => setActiveResume({ ...activeResume, contact_details: { ...activeResume.contact_details, email: e.target.value } })} /></div>
                  <div className="col-md-6"><input className="form-control form-control-sm" placeholder="Phone" value={activeResume.contact_details?.phone || ""} onChange={(e) => setActiveResume({ ...activeResume, contact_details: { ...activeResume.contact_details, phone: e.target.value } })} /></div>
                  <div className="col-md-6"><input className="form-control form-control-sm" placeholder="Location" value={activeResume.contact_details?.location || ""} onChange={(e) => setActiveResume({ ...activeResume, contact_details: { ...activeResume.contact_details, location: e.target.value } })} /></div>
                </div>
                <textarea className="form-control form-control-sm" rows={3} placeholder="Professional Summary" value={activeResume.summary || ""} onChange={(e) => setActiveResume({ ...activeResume, summary: e.target.value })} />
                <div>
                  <label className="form-label small fw-semibold">Skills (comma separated)</label>
                  <input
                    className="form-control form-control-sm"
                    value={(activeResume.skills || []).join(", ")}
                    onChange={(e) => setActiveResume({ ...activeResume, skills: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) })}
                  />
                </div>
                <div className="sl-card-muted">
                  <div className="small fw-semibold mb-1">Live Resume Preview</div>
                  <div className="fw-bold">{activeResume.contact_details?.full_name || activeResume.title}</div>
                  <div className="small text-muted">{activeResume.contact_details?.email} {activeResume.contact_details?.phone ? `• ${activeResume.contact_details.phone}` : ""}</div>
                  <p className="small mt-2 mb-1">{activeResume.summary}</p>
                  <div className="small"><strong>Skills:</strong> {(activeResume.skills || []).join(", ")}</div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "interview" && (
        <div className="d-flex flex-column gap-3">
          {interviews.map((q) => (
            <div key={q.id} className="sl-card">
              <div className="d-flex justify-content-between align-items-start mb-2">
                <span className="sl-badge-teal text-uppercase">{q.category} • {q.difficulty}</span>
                <div className="d-flex gap-2">
                  <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={async () => { await apiClient.post(`/career/interview/${q.id}/toggle_bookmark/`); loadAll(); }}>
                    <Bookmark size={13} fill={q.is_bookmarked ? "currentColor" : "none"} />
                  </button>
                  <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={async () => { await apiClient.post(`/career/interview/${q.id}/mark_practiced/`); loadAll(); }}>
                    {q.is_practiced ? "Practiced" : "Mark Practiced"}
                  </button>
                </div>
              </div>
              <h2 className="h6">{q.question}</h2>
              <p className="small mb-1"><strong>Sample Answer:</strong> {q.sample_answer}</p>
              {q.explanation && <div className="small text-muted">{q.explanation}</div>}
            </div>
          ))}
        </div>
      )}

      {tab === "aptitude" && (
        <div className="sl-card d-flex flex-column gap-3">
          <h2 className="h5 mb-0">Aptitude Practice</h2>
          {aptitudeQs.map((q, idx) => (
            <div key={q.id} className="sl-card-muted">
              <div className="fw-semibold small mb-2">Q{idx + 1}. {q.prompt}</div>
              <div className="d-flex flex-column gap-1">
                {q.options.map((opt, oIdx) => (
                  <label key={oIdx} className="small d-flex align-items-center gap-2">
                    <input type="radio" name={`apt-${q.id}`} checked={aptAnswers[q.id] === oIdx} onChange={() => setAptAnswers({ ...aptAnswers, [q.id]: oIdx })} />
                    <span>{opt}</span>
                  </label>
                ))}
              </div>
            </div>
          ))}
          <button type="button" className="sl-btn-primary btn-sm align-self-start" onClick={submitAptitude}>Submit Aptitude Answers</button>
          {aptResult && (
            <div className="alert alert-info small mb-0">
              Score: {aptResult.correct_count}/{aptResult.total_questions} ({aptResult.score_percent}%)
              {aptResult.answers_snapshot.map((s, i) => (
                <div key={i} className="mt-1">• Q{i + 1}: {s.is_correct ? "Correct" : "Incorrect"} — {s.solution}</div>
              ))}
            </div>
          )}
        </div>
      )}

      {tab === "coding" && (
        <div className="row g-3">
          <div className="col-md-4">
            <div className="sl-card d-flex flex-column gap-2">
              <h2 className="h6 d-flex align-items-center gap-2"><Code2 size={16} /> Challenges</h2>
              {challenges.map((ch) => (
                <button
                  key={ch.id}
                  type="button"
                  onClick={() => { setActiveChallenge(ch); setCodeFeedback(null); }}
                  className="btn btn-sm text-start p-2 border"
                  style={{ backgroundColor: activeChallenge?.id === ch.id ? "var(--sl-teal-soft)" : "var(--sl-surface-muted)", color: "var(--sl-text)" }}
                >
                  <div className="fw-semibold">{ch.title}</div>
                  <div className="small text-muted">{ch.topic} • {ch.difficulty}</div>
                </button>
              ))}
            </div>
          </div>
          <div className="col-md-8">
            {activeChallenge && (
              <div className="sl-card d-flex flex-column gap-3">
                <h2 className="h5 mb-0">{activeChallenge.title}</h2>
                <p className="small mb-0">{activeChallenge.problem_statement}</p>
                <div className="sl-card-muted small">
                  <strong>Sample Cases:</strong> {JSON.stringify(activeChallenge.sample_test_cases)}
                </div>
                <textarea className="form-control font-monospace small" rows={8} placeholder="Write your algorithm solution here for structured review..." value={codeDraft} onChange={(e) => setCodeDraft(e.target.value)} />
                <button type="button" className="sl-btn-primary btn-sm align-self-start" onClick={submitCoding}>Submit &amp; Compare Approach</button>
                {codeFeedback && (
                  <div className="sl-card-muted small">
                    <div className="text-muted mb-1">{codeFeedback.execution_notice}</div>
                    <div><strong>Verified Approach:</strong> {codeFeedback.reference_approach}</div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "jobs" && (
        <div className="row g-3">
          <div className="col-lg-6">
            <div className="sl-card d-flex flex-column gap-2">
              <h2 className="h5 mb-1">Opportunities</h2>
              {opportunities.map((o) => (
                <div key={o.id} className="sl-card-muted py-2 px-3 small">
                  <div className="d-flex justify-content-between">
                    <strong>{o.role_title} — {o.company_name}</strong>
                    <span className={o.source_type === "verified_partner" ? "sl-badge-teal" : "sl-badge-gold"}>
                      {o.source_type === "verified_partner" ? "Verified Partner" : "External Listing"}
                    </span>
                  </div>
                  <div className="text-muted mt-1">{o.location} • {o.description}</div>
                </div>
              ))}
            </div>
          </div>
          <div className="col-lg-6">
            <div className="sl-card d-flex flex-column gap-3">
              <h2 className="h5 mb-0">Application Tracker</h2>
              <form onSubmit={addApplication} className="row g-2">
                <div className="col-md-5"><input className="form-control form-control-sm" required placeholder="Company" value={appForm.company_name} onChange={(e) => setAppForm({ ...appForm, company_name: e.target.value })} /></div>
                <div className="col-md-4"><input className="form-control form-control-sm" required placeholder="Role" value={appForm.role_title} onChange={(e) => setAppForm({ ...appForm, role_title: e.target.value })} /></div>
                <div className="col-md-3"><button type="submit" className="sl-btn-primary btn-sm w-100">Track</button></div>
              </form>
              {applications.map((a) => (
                <div key={a.id} className="sl-card-muted py-2 px-3 small d-flex justify-content-between align-items-center">
                  <div>
                    <strong>{a.company_name}</strong> — {a.role_title}
                  </div>
                  <select
                    className="form-select form-select-sm w-auto"
                    value={a.status}
                    onChange={async (e) => {
                      await apiClient.patch(`/career/applications/${a.id}/`, { status: e.target.value });
                      loadAll();
                    }}
                  >
                    <option value="saved">Saved</option>
                    <option value="applied">Applied</option>
                    <option value="interview">Interview</option>
                    <option value="offer">Offer</option>
                    <option value="rejected">Rejected</option>
                  </select>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
