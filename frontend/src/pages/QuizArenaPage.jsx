import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Award, CheckCircle2, Clock, Flag, Plus, RotateCcw, Sparkles, Trophy } from "lucide-react";
import apiClient, { extractErrorMessage } from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

export default function QuizArenaPage() {
  const dispatch = useDispatch();
  const [tab, setTab] = useState("browse"); // browse | revision | leaderboard | history | create
  const [quizzes, setQuizzes] = useState([]);
  const [revisions, setRevisions] = useState([]);
  const [leaderboard, setLeaderboard] = useState([]);
  const [history, setHistory] = useState([]);

  // Active attempt state
  const [activeAttempt, setActiveAttempt] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState({});
  const [markedMap, setMarkedMap] = useState({});
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [resultData, setResultData] = useState(null);

  // Create quiz state
  const [newQuiz, setNewQuiz] = useState({
    title: "", subject_name: "", topic_name: "", difficulty: "medium",
    time_limit_minutes: 10, negative_marking_enabled: false,
  });
  const [newQuestion, setNewQuestion] = useState({
    quizId: "", prompt: "", question_type: "single_choice", marks: 1, explanation: "",
    optA: "", optB: "", optC: "", optD: "", correctOpt: "A", expected_answer: "",
  });

  const loadBrowse = async () => {
    const [qRes, rRes, lRes, hRes] = await Promise.all([
      apiClient.get("/quizzes/quizzes/"),
      apiClient.get("/quizzes/smart-revision/due/"),
      apiClient.get("/quizzes/quizzes/leaderboard/"),
      apiClient.get("/quizzes/attempts/"),
    ]);
    setQuizzes(qRes.data.results || qRes.data || []);
    setRevisions(rRes.data || []);
    setLeaderboard(lRes.data || []);
    setHistory(hRes.data.results || hRes.data || []);
  };

  useEffect(() => {
    loadBrowse();
  }, []);

  useEffect(() => {
    if (!activeAttempt || resultData) return undefined;
    const timer = setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          handleSubmitAttempt();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [activeAttempt?.id, resultData]);

  const startQuiz = async (quizId, onlyIds = null) => {
    try {
      const res = await apiClient.post(`/quizzes/quizzes/${quizId}/start/`);
      const att = res.data.attempt;
      let qs = res.data.questions || [];
      if (onlyIds) qs = qs.filter((q) => onlyIds.includes(q.id));
      const initialAns = {};
      const initialMarked = {};
      (res.data.saved_answers || []).forEach((s) => {
        initialAns[s.question_id] = {
          selected_option_ids: s.selected_option_ids || [],
          text_response: s.text_response || "",
          matching_response: s.matching_response || {},
        };
        initialMarked[s.question_id] = Boolean(s.is_marked_for_review);
      });
      setActiveAttempt(att);
      setQuestions(qs);
      setAnswers(initialAns);
      setMarkedMap(initialMarked);
      setCurrentIdx(0);
      setResultData(null);
      const remaining = att.expires_at ? Math.max(0, Math.floor((new Date(att.expires_at) - Date.now()) / 1000)) : 600;
      setSecondsLeft(remaining);
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const saveAnswerServer = async (qid, payload, marked) => {
    if (!activeAttempt) return;
    await apiClient
      .post(`/quizzes/attempts/${activeAttempt.id}/save_answer/`, {
        question_id: qid,
        selected_option_ids: payload.selected_option_ids || [],
        text_response: payload.text_response || "",
        matching_response: payload.matching_response || {},
        is_marked_for_review: Boolean(marked),
      })
      .catch(() => {});
  };

  const updateAnswer = (q, nextPayload) => {
    const next = { ...answers, [q.id]: nextPayload };
    setAnswers(next);
    saveAnswerServer(q.id, nextPayload, markedMap[q.id]);
  };

  const toggleMark = (q) => {
    const nextVal = !markedMap[q.id];
    setMarkedMap({ ...markedMap, [q.id]: nextVal });
    saveAnswerServer(q.id, answers[q.id] || {}, nextVal);
  };

  const handleSubmitAttempt = async () => {
    if (!activeAttempt) return;
    try {
      const payload = Object.entries(answers).map(([question_id, val]) => ({
        question_id,
        selected_option_ids: val.selected_option_ids || [],
        text_response: val.text_response || "",
        matching_response: val.matching_response || {},
        is_marked_for_review: Boolean(markedMap[question_id]),
      }));
      const res = await apiClient.post(`/quizzes/attempts/${activeAttempt.id}/submit/`, { answers: payload });
      setResultData(res.data);
      setActiveAttempt(null);
      loadBrowse();
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const reviewRevisionItem = async (id, quality) => {
    await apiClient.post(`/quizzes/smart-revision/${id}/review/`, { quality });
    dispatch(pushToast({ type: "success", message: "Revision schedule updated." }));
    loadBrowse();
  };

  const handleCreateQuiz = async (e) => {
    e.preventDefault();
    const res = await apiClient.post("/quizzes/quizzes/", newQuiz);
    setNewQuestion({ ...newQuestion, quizId: res.data.id });
    dispatch(pushToast({ type: "success", message: "Quiz created! Now add questions below." }));
    loadBrowse();
  };

  const handleAddQuestion = async (e) => {
    e.preventDefault();
    if (!newQuestion.quizId) return;
    const options =
      newQuestion.question_type === "single_choice" || newQuestion.question_type === "multiple_select"
        ? [
            { text: newQuestion.optA, is_correct: newQuestion.correctOpt === "A", order_index: 0 },
            { text: newQuestion.optB, is_correct: newQuestion.correctOpt === "B", order_index: 1 },
            { text: newQuestion.optC, is_correct: newQuestion.correctOpt === "C", order_index: 2 },
            { text: newQuestion.optD, is_correct: newQuestion.correctOpt === "D", order_index: 3 },
          ].filter((o) => o.text.trim())
        : newQuestion.question_type === "true_false"
        ? [
            { text: "True", is_correct: newQuestion.correctOpt === "A", order_index: 0 },
            { text: "False", is_correct: newQuestion.correctOpt === "B", order_index: 1 },
          ]
        : [];
    await apiClient.post(`/quizzes/quizzes/${newQuestion.quizId}/questions/`, {
      prompt: newQuestion.prompt,
      question_type: newQuestion.question_type,
      marks: Number(newQuestion.marks),
      explanation: newQuestion.explanation,
      expected_answer: newQuestion.expected_answer,
      options,
    });
    dispatch(pushToast({ type: "success", message: "Question added to quiz." }));
    setNewQuestion({ ...newQuestion, prompt: "", optA: "", optB: "", optC: "", optD: "", explanation: "", expected_answer: "" });
    loadBrowse();
  };

  // Active Quiz Player View
  if (activeAttempt && questions.length > 0) {
    const q = questions[currentIdx];
    const currentAns = answers[q.id] || {};
    const mins = Math.floor(secondsLeft / 60);
    const secs = String(secondsLeft % 60).padStart(2, "0");

    return (
      <div className="row g-3">
        <div className="col-lg-8">
          <div className="sl-card d-flex flex-column gap-3">
            <div className="d-flex justify-content-between align-items-center border-bottom pb-2">
              <span className="sl-badge-teal">Question {currentIdx + 1} of {questions.length}</span>
              <span className="sl-badge-gold d-inline-flex align-items-center gap-1">
                <Clock size={14} /> {mins}:{secs}
              </span>
            </div>

            <div className="h5 mb-1">{q.prompt}</div>
            <div className="small text-muted">Marks: {q.marks}</div>

            {(q.question_type === "single_choice" || q.question_type === "true_false") && (
              <div className="d-flex flex-column gap-2">
                {q.options.map((opt) => {
                  const selected = (currentAns.selected_option_ids || []).includes(opt.id);
                  return (
                    <label key={opt.id} className="sl-card-muted d-flex align-items-center gap-2 py-2 px-3" style={{ cursor: "pointer" }}>
                      <input
                        type="radio"
                        name={`q-${q.id}`}
                        checked={selected}
                        onChange={() => updateAnswer(q, { ...currentAns, selected_option_ids: [opt.id] })}
                      />
                      <span>{opt.text}</span>
                    </label>
                  );
                })}
              </div>
            )}

            {q.question_type === "multiple_select" && (
              <div className="d-flex flex-column gap-2">
                {q.options.map((opt) => {
                  const list = currentAns.selected_option_ids || [];
                  const checked = list.includes(opt.id);
                  return (
                    <label key={opt.id} className="sl-card-muted d-flex align-items-center gap-2 py-2 px-3" style={{ cursor: "pointer" }}>
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => {
                          const next = checked ? list.filter((x) => x !== opt.id) : [...list, opt.id];
                          updateAnswer(q, { ...currentAns, selected_option_ids: next });
                        }}
                      />
                      <span>{opt.text}</span>
                    </label>
                  );
                })}
              </div>
            )}

            {(q.question_type === "fill_blank" || q.question_type === "short_answer") && (
              <input
                className="form-control"
                placeholder="Type your answer..."
                value={currentAns.text_response || ""}
                onChange={(e) => updateAnswer(q, { ...currentAns, text_response: e.target.value })}
              />
            )}

            <div className="d-flex justify-content-between pt-3 border-top">
              <div className="d-flex gap-2">
                <button type="button" className="sl-btn-outline btn-sm" disabled={currentIdx === 0} onClick={() => setCurrentIdx((i) => i - 1)}>
                  Previous
                </button>
                <button type="button" className="sl-btn-outline btn-sm" onClick={() => toggleMark(q)}>
                  <Flag size={14} /> {markedMap[q.id] ? "Unmark" : "Mark for Review"}
                </button>
              </div>
              <div className="d-flex gap-2">
                {currentIdx < questions.length - 1 ? (
                  <button type="button" className="sl-btn-primary btn-sm" onClick={() => setCurrentIdx((i) => i + 1)}>
                    Next
                  </button>
                ) : (
                  <button type="button" className="sl-btn-primary btn-sm" onClick={handleSubmitAttempt}>
                    Submit Quiz
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>

        <div className="col-lg-4">
          <div className="sl-card">
            <h2 className="h6 mb-3">Question Navigator</h2>
            <div className="d-flex flex-wrap gap-2 mb-3">
              {questions.map((item, idx) => {
                const answered = (answers[item.id]?.selected_option_ids?.length || answers[item.id]?.text_response);
                const marked = markedMap[item.id];
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setCurrentIdx(idx)}
                    className={`btn btn-sm ${idx === currentIdx ? "btn-dark" : marked ? "btn-warning" : answered ? "btn-success" : "btn-outline-secondary"}`}
                    style={{ width: 38 }}
                  >
                    {idx + 1}
                  </button>
                );
              })}
            </div>
            <button type="button" className="sl-btn-primary w-100" onClick={handleSubmitAttempt}>
              Finish &amp; Grade Quiz
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Results View
  if (resultData) {
    const att = resultData.attempt;
    return (
      <div className="sl-card d-flex flex-column gap-3">
        <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 border-bottom pb-3">
          <div>
            <h1 className="h4 mb-1">{att.quiz_title} — Results</h1>
            <div className="small text-muted">
              Score: <strong>{att.score} / {att.max_score}</strong> • Correct: {att.correct_count} • Wrong: {att.wrong_count} • Unanswered: {att.unanswered_count}
            </div>
          </div>
          <div className="d-flex gap-2">
            <button type="button" className="sl-btn-outline btn-sm" onClick={() => setResultData(null)}>Back to Arena</button>
          </div>
        </div>

        {(resultData.breakdown || []).map((item, idx) => (
          <div key={item.question_id} className="sl-card-muted">
            <div className="d-flex justify-content-between align-items-start mb-1">
              <strong className="small">Q{idx + 1}. {item.prompt}</strong>
              <span className={item.is_correct ? "sl-badge-teal" : "sl-badge-gold"}>
                {item.marks_awarded} / {item.marks}
              </span>
            </div>
            {item.options?.length > 0 && (
              <div className="small mt-1">
                Correct answer: <strong>{item.options.filter((o) => o.is_correct).map((o) => o.text).join(", ")}</strong>
              </div>
            )}
            {item.expected_answer && <div className="small mt-1">Expected: <strong>{item.expected_answer}</strong></div>}
            {item.explanation && <div className="small text-muted mt-1">Explanation: {item.explanation}</div>}
          </div>
        ))}
      </div>
    );
  }

  return (
    <div className="d-flex flex-column gap-3">
      <div className="sl-card d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div>
          <h1 className="h3 mb-0 d-flex align-items-center gap-2"><Sparkles size={20} style={{ color: "var(--sl-teal)" }} /> Quiz Arena</h1>
          <p className="text-muted small mb-0">Practice quizzes, daily challenges, leaderboards, and smart revision.</p>
        </div>
        <div className="d-flex flex-wrap gap-2">
          <button type="button" className={tab === "browse" ? "sl-btn-primary btn-sm" : "sl-btn-outline btn-sm"} onClick={() => setTab("browse")}>Quizzes</button>
          <button type="button" className={tab === "revision" ? "sl-btn-primary btn-sm" : "sl-btn-outline btn-sm"} onClick={() => setTab("revision")}>Smart Revision ({revisions.length})</button>
          <button type="button" className={tab === "history" ? "sl-btn-primary btn-sm" : "sl-btn-outline btn-sm"} onClick={() => setTab("history")}>History</button>
          <button type="button" className={tab === "leaderboard" ? "sl-btn-primary btn-sm" : "sl-btn-outline btn-sm"} onClick={() => setTab("leaderboard")}>Leaderboard</button>
          <button type="button" className={tab === "create" ? "sl-btn-primary btn-sm" : "sl-btn-outline btn-sm"} onClick={() => setTab("create")}><Plus size={14} /> Create Quiz</button>
        </div>
      </div>

      {tab === "browse" && (
        <div className="row g-3">
          {quizzes.length === 0 ? (
            <div className="col-12"><div className="sl-card text-center py-5 text-muted">No published quizzes yet. Create one using &ldquo;Create Quiz&rdquo;.</div></div>
          ) : (
            quizzes.map((qz) => (
              <div className="col-md-6 col-xl-4" key={qz.id}>
                <div className="sl-card h-100 d-flex flex-column justify-content-between gap-2">
                  <div>
                    <div className="d-flex justify-content-between mb-2">
                      <span className="sl-badge-teal">{qz.subject_name}</span>
                      {qz.is_daily_challenge && <span className="sl-badge-gold">Daily Challenge</span>}
                    </div>
                    <h2 className="h6 mb-1">{qz.title}</h2>
                    <p className="small text-muted mb-2">{qz.description}</p>
                    <div className="small text-muted">
                      {qz.question_count} questions • {qz.time_limit_minutes}m • {qz.difficulty}
                      {qz.negative_marking_enabled && " • Negative marking"}
                    </div>
                  </div>
                  <button type="button" className="sl-btn-primary btn-sm w-100 mt-2" onClick={() => startQuiz(qz.id)}>
                    Start Quiz
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {tab === "revision" && (
        <div className="sl-card d-flex flex-column gap-3">
          <h2 className="h5 mb-0 d-flex align-items-center gap-2"><RotateCcw size={18} /> Smart Revision Queue (Due Items)</h2>
          {revisions.length === 0 ? (
            <p className="text-muted small mb-0">No revision questions due right now. Missed quiz questions appear here automatically.</p>
          ) : (
            revisions.map((item) => (
              <div key={item.id} className="sl-card-muted d-flex flex-column gap-2">
                <div className="fw-semibold small">{item.prompt}</div>
                <div className="small">Answer Key: <strong>{item.correct_answer_summary}</strong></div>
                {item.explanation && <div className="small text-muted">{item.explanation}</div>}
                <div className="d-flex gap-2">
                  <button type="button" className="sl-btn-outline btn-sm" onClick={() => reviewRevisionItem(item.id, 2)}>Still Unsure (1d)</button>
                  <button type="button" className="sl-btn-primary btn-sm" onClick={() => reviewRevisionItem(item.id, 5)}>Got It</button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {tab === "history" && (
        <div className="sl-card">
          <h2 className="h5 mb-3">Practice Attempt History</h2>
          {history.length === 0 ? (
            <p className="text-muted small mb-0">No quiz attempts recorded yet.</p>
          ) : (
            <div className="table-responsive">
              <table className="table table-sm">
                <thead><tr><th>Quiz</th><th>Subject</th><th>Score</th><th>Status</th></tr></thead>
                <tbody>
                  {history.map((h) => (
                    <tr key={h.id}>
                      <td>{h.quiz_title}</td>
                      <td>{h.subject_name}</td>
                      <td>{h.score} / {h.max_score}</td>
                      <td className="text-capitalize">{h.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {tab === "leaderboard" && (
        <div className="sl-card">
          <h2 className="h5 mb-3 d-flex align-items-center gap-2"><Trophy size={18} style={{ color: "var(--sl-gold)" }} /> Top Scores</h2>
          <div className="table-responsive">
            <table className="table table-sm">
              <thead><tr><th>#</th><th>Learner</th><th>Attempts</th><th>Best Score</th><th>Avg Score</th></tr></thead>
              <tbody>
                {leaderboard.map((row, i) => (
                  <tr key={row.user__id}>
                    <td>{i + 1}</td>
                    <td>{row.user__full_name}</td>
                    <td>{row.attempts_count}</td>
                    <td>{row.best_score}</td>
                    <td>{Number(row.avg_score || 0).toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "create" && (
        <div className="row g-3">
          <div className="col-md-5">
            <form onSubmit={handleCreateQuiz} className="sl-card d-flex flex-column gap-2">
              <h2 className="h6 mb-1">1. Create Quiz</h2>
              <input className="form-control form-control-sm" required placeholder="Quiz Title" value={newQuiz.title} onChange={(e) => setNewQuiz({ ...newQuiz, title: e.target.value })} />
              <input className="form-control form-control-sm" required placeholder="Subject" value={newQuiz.subject_name} onChange={(e) => setNewQuiz({ ...newQuiz, subject_name: e.target.value })} />
              <div className="row g-2">
                <div className="col-6">
                  <select className="form-select form-select-sm" value={newQuiz.difficulty} onChange={(e) => setNewQuiz({ ...newQuiz, difficulty: e.target.value })}>
                    <option value="easy">Easy</option>
                    <option value="medium">Medium</option>
                    <option value="hard">Hard</option>
                  </select>
                </div>
                <div className="col-6">
                  <input type="number" min="1" className="form-control form-control-sm" value={newQuiz.time_limit_minutes} onChange={(e) => setNewQuiz({ ...newQuiz, time_limit_minutes: Number(e.target.value) })} />
                </div>
              </div>
              <label className="small"><input type="checkbox" className="form-check-input me-2" checked={newQuiz.negative_marking_enabled} onChange={(e) => setNewQuiz({ ...newQuiz, negative_marking_enabled: e.target.checked })} /> Enable Negative Marking</label>
              <button type="submit" className="sl-btn-primary btn-sm">Create Quiz</button>
            </form>
          </div>
          <div className="col-md-7">
            <form onSubmit={handleAddQuestion} className="sl-card d-flex flex-column gap-2">
              <h2 className="h6 mb-1">2. Add Question to Quiz</h2>
              <select className="form-select form-select-sm" required value={newQuestion.quizId} onChange={(e) => setNewQuestion({ ...newQuestion, quizId: e.target.value })}>
                <option value="">Select Quiz...</option>
                {quizzes.map((q) => <option key={q.id} value={q.id}>{q.title}</option>)}
              </select>
              <div className="row g-2">
                <div className="col-8">
                  <select className="form-select form-select-sm" value={newQuestion.question_type} onChange={(e) => setNewQuestion({ ...newQuestion, question_type: e.target.value })}>
                    <option value="single_choice">Single Choice MCQ</option>
                    <option value="multiple_select">Multiple Select</option>
                    <option value="true_false">True / False</option>
                    <option value="fill_blank">Fill in the Blank</option>
                  </select>
                </div>
                <div className="col-4">
                  <input type="number" step="0.5" min="0.5" className="form-control form-control-sm" value={newQuestion.marks} onChange={(e) => setNewQuestion({ ...newQuestion, marks: e.target.value })} />
                </div>
              </div>
              <textarea className="form-control form-control-sm" required rows={2} placeholder="Question prompt" value={newQuestion.prompt} onChange={(e) => setNewQuestion({ ...newQuestion, prompt: e.target.value })} />
              {newQuestion.question_type === "fill_blank" ? (
                <input className="form-control form-control-sm" required placeholder="Expected answer (use | for variants)" value={newQuestion.expected_answer} onChange={(e) => setNewQuestion({ ...newQuestion, expected_answer: e.target.value })} />
              ) : newQuestion.question_type !== "true_false" ? (
                <div className="row g-2">
                  <div className="col-6"><input className="form-control form-control-sm" placeholder="Option A" value={newQuestion.optA} onChange={(e) => setNewQuestion({ ...newQuestion, optA: e.target.value })} /></div>
                  <div className="col-6"><input className="form-control form-control-sm" placeholder="Option B" value={newQuestion.optB} onChange={(e) => setNewQuestion({ ...newQuestion, optB: e.target.value })} /></div>
                  <div className="col-6"><input className="form-control form-control-sm" placeholder="Option C" value={newQuestion.optC} onChange={(e) => setNewQuestion({ ...newQuestion, optC: e.target.value })} /></div>
                  <div className="col-6"><input className="form-control form-control-sm" placeholder="Option D" value={newQuestion.optD} onChange={(e) => setNewQuestion({ ...newQuestion, optD: e.target.value })} /></div>
                </div>
              ) : null}
              {newQuestion.question_type !== "fill_blank" && (
                <select className="form-select form-select-sm" value={newQuestion.correctOpt} onChange={(e) => setNewQuestion({ ...newQuestion, correctOpt: e.target.value })}>
                  <option value="A">Correct: Option A / True</option>
                  <option value="B">Correct: Option B / False</option>
                  <option value="C">Correct: Option C</option>
                  <option value="D">Correct: Option D</option>
                </select>
              )}
              <input className="form-control form-control-sm" placeholder="Explanation (shown after submission)" value={newQuestion.explanation} onChange={(e) => setNewQuestion({ ...newQuestion, explanation: e.target.value })} />
              <button type="submit" className="sl-btn-primary btn-sm">Add Question</button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
