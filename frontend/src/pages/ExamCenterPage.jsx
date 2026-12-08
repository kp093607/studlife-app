import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { ClipboardCheck, Clock, ShieldCheck } from "lucide-react";
import apiClient, { extractErrorMessage } from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

export default function ExamCenterPage() {
  const dispatch = useDispatch();
  const [exams, setExams] = useState([]);
  const [attempts, setAttempts] = useState([]);
  const [activeAttempt, setActiveAttempt] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState({});
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [inviteCode, setInviteCode] = useState("");
  const [scorecard, setScorecard] = useState(null);

  const loadData = async () => {
    const [eRes, aRes] = await Promise.all([
      apiClient.get("/examinations/exams/"),
      apiClient.get("/examinations/attempts/"),
    ]);
    setExams(eRes.data.results || eRes.data || []);
    setAttempts(aRes.data.results || aRes.data || []);
  };

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (!activeAttempt) return undefined;
    const timer = setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          submitExam();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [activeAttempt?.id]);

  const startExam = async (exam) => {
    try {
      const res = await apiClient.post(`/examinations/exams/${exam.id}/start/`, { invite_code: inviteCode });
      const att = res.data.attempt;
      const ansMap = {};
      (res.data.saved_answers || []).forEach((s) => {
        ansMap[s.question_id] = {
          selected_option_ids: s.selected_option_ids || [],
          descriptive_text: s.descriptive_text || "",
        };
      });
      setActiveAttempt(att);
      setQuestions(res.data.questions || []);
      setAnswers(ansMap);
      setCurrentIdx(0);
      setScorecard(null);
      setSecondsLeft(Math.max(0, Math.floor((new Date(att.expires_at) - Date.now()) / 1000)));
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const updateAnswer = (q, nextVal) => {
    setAnswers({ ...answers, [q.id]: nextVal });
    if (activeAttempt) {
      apiClient.post(`/examinations/attempts/${activeAttempt.id}/save_answer/`, { question_id: q.id, ...nextVal }).catch(() => {});
    }
  };

  const submitExam = async () => {
    if (!activeAttempt) return;
    try {
      const payload = Object.entries(answers).map(([question_id, val]) => ({
        question_id,
        selected_option_ids: val.selected_option_ids || [],
        descriptive_text: val.descriptive_text || "",
      }));
      await apiClient.post(`/examinations/attempts/${activeAttempt.id}/submit/`, { answers: payload });
      dispatch(pushToast({ type: "success", message: "Examination submitted and recorded immutably." }));
      const scRes = await apiClient.get(`/examinations/attempts/${activeAttempt.id}/scorecard/`);
      setScorecard(scRes.data);
      setActiveAttempt(null);
      loadData();
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const viewScorecard = async (attemptId) => {
    const res = await apiClient.get(`/examinations/attempts/${attemptId}/scorecard/`);
    setScorecard(res.data);
  };

  if (activeAttempt && questions.length > 0) {
    const q = questions[currentIdx];
    const cur = answers[q.id] || {};
    const mins = Math.floor(secondsLeft / 60);
    const secs = String(secondsLeft % 60).padStart(2, "0");

    return (
      <div className="sl-card d-flex flex-column gap-3">
        <div className="d-flex justify-content-between align-items-center border-bottom pb-2">
          <div>
            <strong>{activeAttempt.exam_title}</strong>
            <div className="small text-muted">Question {currentIdx + 1} / {questions.length} {q.section_title ? `• ${q.section_title}` : ""}</div>
          </div>
          <span className="sl-badge-gold d-inline-flex align-items-center gap-1"><Clock size={14} /> {mins}:{secs}</span>
        </div>

        <div className="h5">{q.prompt}</div>

        {q.question_type === "descriptive" ? (
          <textarea
            className="form-control"
            rows={6}
            placeholder="Write your descriptive answer..."
            value={cur.descriptive_text || ""}
            onChange={(e) => updateAnswer(q, { ...cur, descriptive_text: e.target.value })}
          />
        ) : (
          <div className="d-flex flex-column gap-2">
            {q.options.map((o) => {
              const checked = (cur.selected_option_ids || []).includes(o.id);
              return (
                <label key={o.id} className="sl-card-muted d-flex align-items-center gap-2 py-2 px-3" style={{ cursor: "pointer" }}>
                  <input
                    type={q.question_type === "multiple_select" ? "checkbox" : "radio"}
                    name={`ex-${q.id}`}
                    checked={checked}
                    onChange={() => {
                      if (q.question_type === "multiple_select") {
                        const list = cur.selected_option_ids || [];
                        const next = checked ? list.filter((x) => x !== o.id) : [...list, o.id];
                        updateAnswer(q, { ...cur, selected_option_ids: next });
                      } else {
                        updateAnswer(q, { ...cur, selected_option_ids: [o.id] });
                      }
                    }}
                  />
                  <span>{o.text}</span>
                </label>
              );
            })}
          </div>
        )}

        <div className="d-flex justify-content-between pt-3 border-top">
          <button type="button" className="sl-btn-outline btn-sm" disabled={currentIdx === 0} onClick={() => setCurrentIdx((i) => i - 1)}>Previous</button>
          <div className="d-flex gap-2">
            {currentIdx < questions.length - 1 && (
              <button type="button" className="sl-btn-outline btn-sm" onClick={() => setCurrentIdx((i) => i + 1)}>Next</button>
            )}
            <button type="button" className="sl-btn-primary btn-sm" onClick={submitExam}>Confirm &amp; Submit Exam</button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="d-flex flex-column gap-3">
      <div className="sl-card d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div>
          <h1 className="h3 mb-0 d-flex align-items-center gap-2"><ClipboardCheck size={20} style={{ color: "var(--sl-teal)" }} /> Exam Center</h1>
          <p className="text-muted small mb-0">Formal scheduled examinations with server-enforced timers and immutable records.</p>
        </div>
        <div className="d-flex align-items-center gap-2">
          <input className="form-control form-control-sm" placeholder="Invite code (if private)" value={inviteCode} onChange={(e) => setInviteCode(e.target.value)} />
        </div>
      </div>

      {scorecard && (
        <div className="sl-card border-info">
          <div className="d-flex justify-content-between align-items-center mb-2">
            <h2 className="h5 mb-0">Scorecard: {scorecard.attempt.exam_title}</h2>
            <button type="button" className="sl-btn-outline btn-sm" onClick={() => setScorecard(null)}>Close</button>
          </div>
          <div className="small mb-3">
            Total: <strong>{scorecard.attempt.total_score} / {scorecard.attempt.max_score}</strong> • Objective: {scorecard.attempt.objective_score} • Descriptive: {scorecard.attempt.descriptive_score} • Status: <span className="text-capitalize">{scorecard.attempt.status}</span>
          </div>
          {scorecard.answers.map((a, idx) => (
            <div key={a.id} className="sl-card-muted mb-2 py-2 px-3 small">
              <div className="d-flex justify-content-between">
                <strong>Q{idx + 1}. {a.question__prompt}</strong>
                <span className="sl-badge-teal">{a.is_graded ? `${a.marks_awarded} / ${a.question__marks}` : "Pending Teacher Grading"}</span>
              </div>
              {a.teacher_feedback && <div className="text-muted mt-1">Feedback: {a.teacher_feedback}</div>}
            </div>
          ))}
        </div>
      )}

      <div className="row g-3">
        {exams.map((ex) => (
          <div className="col-md-6" key={ex.id}>
            <div className="sl-card h-100 d-flex flex-column justify-content-between gap-2">
              <div>
                <div className="d-flex justify-content-between mb-1">
                  <span className="sl-badge-teal">{ex.subject_name}</span>
                  <span className="sl-badge-gold d-inline-flex align-items-center gap-1"><ShieldCheck size={13} /> {ex.duration_minutes}m</span>
                </div>
                <h2 className="h5 mt-2">{ex.title}</h2>
                <p className="small text-muted">{ex.instructions}</p>
                <div className="small text-muted">{ex.question_count} questions • Max attempts: {ex.max_attempts} • Passing: {ex.passing_percentage}%</div>
              </div>
              <button type="button" className="sl-btn-primary btn-sm mt-2" onClick={() => startExam(ex)}>
                Start / Resume Examination
              </button>
            </div>
          </div>
        ))}
      </div>

      {attempts.length > 0 && (
        <div className="sl-card">
          <h2 className="h5 mb-3">Your Examination History</h2>
          <div className="table-responsive">
            <table className="table table-sm">
              <thead><tr><th>Exam</th><th>Score</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>
                {attempts.map((a) => (
                  <tr key={a.id}>
                    <td>{a.exam_title}</td>
                    <td>{a.total_score} / {a.max_score}</td>
                    <td className="text-capitalize">{a.status}</td>
                    <td>
                      {a.status !== "in_progress" && (
                        <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => viewScorecard(a.id)}>Scorecard</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
