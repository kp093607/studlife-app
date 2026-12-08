import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { GraduationCap, Plus } from "lucide-react";
import apiClient, { extractErrorMessage } from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

export default function TeacherPortalPage() {
  const dispatch = useDispatch();
  const [analytics, setAnalytics] = useState(null);
  const [students, setStudents] = useState([]);
  const [exams, setExams] = useState([]);
  const [submissions, setSubmissions] = useState([]);
  const [selectedScorecard, setSelectedScorecard] = useState(null);
  const [gradeInputs, setGradeInputs] = useState({});

  const [examForm, setExamForm] = useState({
    title: "", subject_name: "", duration_minutes: 45, instructions: "Answer all questions clearly.",
    scheduled_start: "", scheduled_end: "",
  });
  const [qForm, setQForm] = useState({
    examId: "", question_type: "descriptive", prompt: "", marks: 5,
    optA: "", optB: "", correctOpt: "A",
  });

  const loadAll = async () => {
    const [aRes, sRes, eRes] = await Promise.all([
      apiClient.get("/analytics/teacher/"),
      apiClient.get("/auth/teacher/students/"),
      apiClient.get("/examinations/exams/"),
    ]);
    setAnalytics(aRes.data);
    setStudents(sRes.data || []);
    setExams(eRes.data.results || eRes.data || []);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const createExam = async (e) => {
    e.preventDefault();
    try {
      const payload = { ...examForm };
      if (!payload.scheduled_start) delete payload.scheduled_start;
      if (!payload.scheduled_end) delete payload.scheduled_end;
      const res = await apiClient.post("/examinations/exams/", payload);
      setQForm({ ...qForm, examId: res.data.id });
      dispatch(pushToast({ type: "success", message: "Examination created." }));
      loadAll();
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const addExamQuestion = async (e) => {
    e.preventDefault();
    if (!qForm.examId) return;
    const options =
      qForm.question_type === "single_choice"
        ? [
            { text: qForm.optA, is_correct: qForm.correctOpt === "A", order_index: 0 },
            { text: qForm.optB, is_correct: qForm.correctOpt === "B", order_index: 1 },
          ]
        : [];
    await apiClient.post(`/examinations/exams/${qForm.examId}/questions/`, {
      question_type: qForm.question_type,
      prompt: qForm.prompt,
      marks: Number(qForm.marks),
      options,
    });
    dispatch(pushToast({ type: "success", message: "Question added to examination." }));
    setQForm({ ...qForm, prompt: "", optA: "", optB: "" });
    loadAll();
  };

  const viewSubmissions = async (examId) => {
    const res = await apiClient.get(`/examinations/exams/${examId}/submissions/`);
    setSubmissions(res.data || []);
    setSelectedScorecard(null);
  };

  const openGrading = async (attemptId) => {
    const res = await apiClient.get(`/examinations/attempts/${attemptId}/scorecard/`);
    setSelectedScorecard(res.data);
  };

  const submitDescriptiveGrades = async () => {
    if (!selectedScorecard) return;
    const grades = Object.entries(gradeInputs).map(([question_id, val]) => ({
      question_id,
      marks_awarded: Number(val.marks || 0),
      teacher_feedback: val.feedback || "",
    }));
    await apiClient.post(`/examinations/attempts/${selectedScorecard.attempt.id}/grade_descriptive/`, { grades });
    dispatch(pushToast({ type: "success", message: "Descriptive grades saved." }));
    openGrading(selectedScorecard.attempt.id);
    loadAll();
  };

  return (
    <div className="d-flex flex-column gap-4">
      <div className="sl-card d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div>
          <h1 className="h3 mb-0 d-flex align-items-center gap-2"><GraduationCap size={20} style={{ color: "var(--sl-teal)" }} /> Teacher &amp; Mentor Portal</h1>
          <div className="small text-muted">Manage examinations, question banks, descriptive grading, and student progress.</div>
        </div>
        {analytics && (
          <div className="d-flex gap-2">
            <span className="sl-badge-teal">Exams: {analytics.created_examinations}</span>
            <span className="sl-badge-gold">Pending Grading: {analytics.pending_descriptive_grading}</span>
          </div>
        )}
      </div>

      <div className="row g-3">
        <div className="col-lg-6">
          <form onSubmit={createExam} className="sl-card d-flex flex-column gap-2">
            <h2 className="h6">Create Formal Examination</h2>
            <input className="form-control form-control-sm" required placeholder="Exam Title" value={examForm.title} onChange={(e) => setExamForm({ ...examForm, title: e.target.value })} />
            <div className="row g-2">
              <div className="col-8"><input className="form-control form-control-sm" required placeholder="Subject" value={examForm.subject_name} onChange={(e) => setExamForm({ ...examForm, subject_name: e.target.value })} /></div>
              <div className="col-4"><input type="number" className="form-control form-control-sm" value={examForm.duration_minutes} onChange={(e) => setExamForm({ ...examForm, duration_minutes: Number(e.target.value) })} /></div>
            </div>
            <textarea className="form-control form-control-sm" rows={2} value={examForm.instructions} onChange={(e) => setExamForm({ ...examForm, instructions: e.target.value })} />
            <button type="submit" className="sl-btn-primary btn-sm align-self-start"><Plus size={14} /> Create Exam</button>
          </form>
        </div>

        <div className="col-lg-6">
          <form onSubmit={addExamQuestion} className="sl-card d-flex flex-column gap-2">
            <h2 className="h6">Add Examination Question</h2>
            <select className="form-select form-select-sm" required value={qForm.examId} onChange={(e) => setQForm({ ...qForm, examId: e.target.value })}>
              <option value="">Select Exam...</option>
              {exams.map((ex) => <option key={ex.id} value={ex.id}>{ex.title}</option>)}
            </select>
            <div className="row g-2">
              <div className="col-8">
                <select className="form-select form-select-sm" value={qForm.question_type} onChange={(e) => setQForm({ ...qForm, question_type: e.target.value })}>
                  <option value="descriptive">Descriptive (Manual Grade)</option>
                  <option value="single_choice">Objective MCQ</option>
                </select>
              </div>
              <div className="col-4"><input type="number" className="form-control form-control-sm" value={qForm.marks} onChange={(e) => setQForm({ ...qForm, marks: e.target.value })} /></div>
            </div>
            <textarea className="form-control form-control-sm" required rows={2} placeholder="Question prompt" value={qForm.prompt} onChange={(e) => setQForm({ ...qForm, prompt: e.target.value })} />
            {qForm.question_type === "single_choice" && (
              <div className="row g-2">
                <div className="col-5"><input className="form-control form-control-sm" placeholder="Option A" value={qForm.optA} onChange={(e) => setQForm({ ...qForm, optA: e.target.value })} /></div>
                <div className="col-5"><input className="form-control form-control-sm" placeholder="Option B" value={qForm.optB} onChange={(e) => setQForm({ ...qForm, optB: e.target.value })} /></div>
                <div className="col-2">
                  <select className="form-select form-select-sm" value={qForm.correctOpt} onChange={(e) => setQForm({ ...qForm, correctOpt: e.target.value })}>
                    <option value="A">A</option><option value="B">B</option>
                  </select>
                </div>
              </div>
            )}
            <button type="submit" className="sl-btn-primary btn-sm align-self-start">Add Question</button>
          </form>
        </div>
      </div>

      <div className="sl-card">
        <h2 className="h5 mb-3">Examinations &amp; Descriptive Grading</h2>
        <div className="d-flex flex-wrap gap-2 mb-3">
          {exams.map((ex) => (
            <button key={ex.id} type="button" className="sl-btn-outline btn-sm" onClick={() => viewSubmissions(ex.id)}>
              {ex.title} ({ex.question_count} Qs)
            </button>
          ))}
        </div>

        {submissions.length > 0 && (
          <div className="table-responsive mb-3">
            <table className="table table-sm">
              <thead><tr><th>Student</th><th>Status</th><th>Score</th><th>Action</th></tr></thead>
              <tbody>
                {submissions.map((sub) => (
                  <tr key={sub.id}>
                    <td>{sub.student_name} ({sub.student_email})</td>
                    <td>{sub.status}</td>
                    <td>{sub.total_score} / {sub.max_score}</td>
                    <td><button type="button" className="sl-btn-primary btn-sm py-0 px-2" onClick={() => openGrading(sub.id)}>Evaluate</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {selectedScorecard && (
          <div className="sl-card-muted d-flex flex-column gap-2">
            <h3 className="h6 mb-1">Evaluate Submission: {selectedScorecard.attempt.student_name}</h3>
            {selectedScorecard.answers.filter((a) => a.question__question_type === "descriptive").map((a) => (
              <div key={a.id} className="p-2 rounded bg-body border small">
                <div className="fw-semibold">{a.question__prompt} (Max {a.question__marks})</div>
                <div className="my-1 text-muted">Student Answer: {a.descriptive_text || "(blank)"}</div>
                <div className="row g-2">
                  <div className="col-md-3">
                    <input
                      type="number"
                      step="0.5"
                      min="0"
                      max={a.question__marks}
                      className="form-control form-control-sm"
                      placeholder="Marks"
                      defaultValue={a.marks_awarded}
                      onChange={(e) => setGradeInputs({ ...gradeInputs, [a.question_id]: { ...gradeInputs[a.question_id], marks: e.target.value } })}
                    />
                  </div>
                  <div className="col-md-9">
                    <input
                      className="form-control form-control-sm"
                      placeholder="Feedback for student"
                      defaultValue={a.teacher_feedback}
                      onChange={(e) => setGradeInputs({ ...gradeInputs, [a.question_id]: { ...gradeInputs[a.question_id], feedback: e.target.value } })}
                    />
                  </div>
                </div>
              </div>
            ))}
            <button type="button" className="sl-btn-primary btn-sm align-self-start" onClick={submitDescriptiveGrades}>Save Evaluation</button>
          </div>
        )}
      </div>

      <div className="sl-card">
        <h2 className="h5 mb-2">Assigned Institution Students ({students.length})</h2>
        <div className="table-responsive">
          <table className="table table-sm">
            <thead><tr><th>Name</th><th>Email</th><th>Department</th><th>Semester</th></tr></thead>
            <tbody>
              {students.map((st) => (
                <tr key={st.id}><td>{st.full_name}</td><td>{st.email}</td><td>{st.department_name}</td><td>{st.semester_number}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
