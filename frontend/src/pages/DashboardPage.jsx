import React, { useEffect, useRef, useState } from "react";
import { useSelector } from "react-redux";
import { Link } from "react-router-dom";
import gsap from "gsap";
import {
  ArrowRight, Award, BookOpen, Calendar, CheckCircle2,
  Clock, Flame, Settings2, Sparkles, Target,
} from "lucide-react";
import PageSkeleton from "../components/PageSkeleton";
import apiClient, { extractErrorMessage } from "../services/apiClient";

export default function DashboardPage() {
  const reducedMotion = useSelector((state) => state.ui.reducedMotion);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [configuring, setConfiguring] = useState(false);
  const statsRowRef = useRef(null);

  const loadDashboard = async () => {
    setLoading(true);
    try {
      const res = await apiClient.get("/dashboard/overview/");
      setData(res.data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  useEffect(() => {
    if (!data || reducedMotion || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) {
      return;
    }
    if (statsRowRef.current) {
      gsap.fromTo(
        statsRowRef.current.children,
        { opacity: 0, y: 12 },
        { opacity: 1, y: 0, duration: 0.35, stagger: 0.06, ease: "power2.out" }
      );
    }
  }, [data, reducedMotion]);

  const toggleWidget = async (widgetId) => {
    if (!data) return;
    const updated = data.widgets.map((w) => (w.id === widgetId ? { ...w, visible: !w.visible } : w));
    setData({ ...data, widgets: updated });
    await apiClient.patch("/dashboard/widgets/", { widgets: updated }).catch(() => {});
  };

  if (loading) return <PageSkeleton rows={3} />;
  if (error) return <div className="alert alert-danger">{error}</div>;
  if (!data) return null;

  const isVisible = (id) => {
    const w = (data.widgets || []).find((x) => x.id === id);
    return w ? w.visible : true;
  };

  const { user, daily_goal, metrics } = data;

  return (
    <div className="d-flex flex-column gap-4">
      {/* Greeting Header */}
      <div className="sl-card d-flex flex-wrap justify-content-between align-items-center gap-3">
        <div>
          <h1 className="h2 mb-1">Welcome back, {user.full_name}</h1>
          <div className="text-muted small d-flex flex-wrap gap-3">
            {user.institution_name && <span>{user.institution_name}</span>}
            {user.department_name && <span>{user.department_name}</span>}
            {user.course_name && <span>{user.course_name}</span>}
            {user.semester_number && <span>Semester {user.semester_number}</span>}
          </div>
        </div>
        <div className="d-flex align-items-center gap-2">
          <span className="sl-badge-gold d-inline-flex align-items-center gap-1">
            <Award size={14} /> Level {metrics.xp.level} ({metrics.xp.total_xp} XP)
          </span>
          <button type="button" className="sl-btn-outline btn-sm d-inline-flex align-items-center gap-1" onClick={() => setConfiguring((c) => !c)}>
            <Settings2 size={15} /> Customize
          </button>
        </div>
      </div>

      {configuring && (
        <div className="sl-card-muted">
          <div className="fw-semibold small mb-2">Configure Dashboard Widgets</div>
          <div className="d-flex flex-wrap gap-2">
            {(data.widgets || []).map((w) => (
              <button
                key={w.id}
                type="button"
                className={w.visible ? "sl-btn-primary btn-sm" : "sl-btn-outline btn-sm"}
                onClick={() => toggleWidget(w.id)}
              >
                {w.title}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Key Real Metrics Row */}
      <div className="row g-3" ref={statsRowRef}>
        <div className="col-6 col-lg-3">
          <div className="sl-card h-100">
            <div className="d-flex justify-content-between align-items-center text-muted small mb-1">
              <span>Study Streak</span>
              <Flame size={17} style={{ color: "var(--sl-gold)" }} />
            </div>
            <div className="h3 mb-0">{metrics.study_streak_days} day(s)</div>
            <div className="text-muted small">Recorded study sessions</div>
          </div>
        </div>
        <div className="col-6 col-lg-3">
          <div className="sl-card h-100">
            <div className="d-flex justify-content-between align-items-center text-muted small mb-1">
              <span>Total Learning Time</span>
              <Clock size={17} style={{ color: "var(--sl-teal)" }} />
            </div>
            <div className="h3 mb-0">{Math.round(metrics.total_learning_minutes / 60)}h {metrics.total_learning_minutes % 60}m</div>
            <div className="text-muted small">Across all sessions</div>
          </div>
        </div>
        <div className="col-6 col-lg-3">
          <div className="sl-card h-100">
            <div className="d-flex justify-content-between align-items-center text-muted small mb-1">
              <span>Quizzes Completed</span>
              <Sparkles size={17} style={{ color: "var(--sl-teal)" }} />
            </div>
            <div className="h3 mb-0">{metrics.quizzes_completed}</div>
            <div className="text-muted small">{metrics.due_flashcards} flashcard(s) due</div>
          </div>
        </div>
        <div className="col-6 col-lg-3">
          <div className="sl-card h-100">
            <div className="d-flex justify-content-between align-items-center text-muted small mb-1">
              <span>Smart Notes</span>
              <BookOpen size={17} style={{ color: "var(--sl-gold)" }} />
            </div>
            <div className="h3 mb-0">{metrics.notes_count}</div>
            <div className="text-muted small">Active personal notes</div>
          </div>
        </div>
      </div>

      {/* Main Widget Grid */}
      <div className="row g-4">
        {isVisible("daily_goals") && (
          <div className="col-lg-6">
            <div className="sl-card h-100">
              <div className="d-flex justify-content-between align-items-center mb-3">
                <h2 className="h5 mb-0 d-flex align-items-center gap-2">
                  <Target size={18} style={{ color: "var(--sl-teal)" }} /> Daily Study Goal
                </h2>
                <span className="sl-badge-teal">{daily_goal.completed_minutes} / {daily_goal.target_minutes} min</span>
              </div>
              <div className="progress mb-3" style={{ height: 10, backgroundColor: "var(--sl-surface-muted)" }}>
                <div
                  className="progress-bar"
                  role="progressbar"
                  style={{ width: `${daily_goal.progress_percent}%`, backgroundColor: "var(--sl-teal)" }}
                />
              </div>
              <div className="d-flex flex-wrap gap-2 mt-3">
                <Link to="/planner" className="sl-btn-primary text-decoration-none btn-sm">Open Pomodoro Timer</Link>
                <Link to="/ai-assistant" className="sl-btn-outline text-decoration-none btn-sm">Ask AI Assistant</Link>
                <Link to="/docstudio/word" className="sl-btn-outline text-decoration-none btn-sm">DOCSTUDIO</Link>
              </div>
            </div>
          </div>
        )}

        {isVisible("recommended_actions") && (
          <div className="col-lg-6">
            <div className="sl-card h-100">
              <h2 className="h5 mb-3">Recommended Next Activities</h2>
              <div className="d-flex flex-column gap-2">
                {data.recommended_activities.map((act, idx) => (
                  <div key={idx} className="sl-card-muted d-flex justify-content-between align-items-center gap-2 py-2 px-3">
                    <div>
                      <div className="fw-semibold small">{act.title}</div>
                      <div className="text-muted" style={{ fontSize: "0.78rem" }}>{act.description}</div>
                    </div>
                    <Link to={act.route} className="sl-btn-outline text-decoration-none btn-sm text-nowrap">
                      {act.action_label} <ArrowRight size={13} />
                    </Link>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {isVisible("today_schedule") && (
          <div className="col-lg-6">
            <div className="sl-card h-100">
              <div className="d-flex justify-content-between align-items-center mb-3">
                <h2 className="h5 mb-0 d-flex align-items-center gap-2">
                  <Calendar size={18} style={{ color: "var(--sl-teal)" }} /> Today&apos;s Schedule
                </h2>
                <Link to="/planner" className="small text-decoration-none" style={{ color: "var(--sl-teal)" }}>Manage</Link>
              </div>
              {data.today_schedule.length === 0 ? (
                <p className="text-muted small mb-0">No timetable classes scheduled for today. Add slots in Study Planner.</p>
              ) : (
                <div className="d-flex flex-column gap-2">
                  {data.today_schedule.map((slot) => (
                    <div key={slot.id} className="sl-card-muted d-flex justify-content-between align-items-center py-2 px-3">
                      <div>
                        <div className="fw-semibold small">{slot.subject_name}</div>
                        <div className="text-muted" style={{ fontSize: "0.78rem" }}>{slot.title || slot.location || "Scheduled class"}</div>
                      </div>
                      <span className="sl-badge-teal">{slot.start_time.slice(0, 5)} – {slot.end_time.slice(0, 5)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {isVisible("upcoming_deadlines") && (
          <div className="col-lg-6">
            <div className="sl-card h-100">
              <div className="d-flex justify-content-between align-items-center mb-3">
                <h2 className="h5 mb-0 d-flex align-items-center gap-2">
                  <CheckCircle2 size={18} style={{ color: "var(--sl-gold)" }} /> Upcoming Deadlines &amp; Exams
                </h2>
                <Link to="/exams" className="small text-decoration-none" style={{ color: "var(--sl-teal)" }}>Exam Center</Link>
              </div>
              {data.upcoming_deadlines.length === 0 && data.upcoming_exams.length === 0 ? (
                <p className="text-muted small mb-0">No pending tasks or upcoming exams right now.</p>
              ) : (
                <div className="d-flex flex-column gap-2">
                  {data.upcoming_exams.map((ex) => (
                    <div key={ex.id} className="sl-card-muted d-flex justify-content-between align-items-center py-2 px-3">
                      <div>
                        <div className="fw-semibold small">{ex.title}</div>
                        <div className="text-muted" style={{ fontSize: "0.78rem" }}>Exam • {ex.subject_name} ({ex.duration_minutes}m)</div>
                      </div>
                      <span className="sl-badge-gold">Exam</span>
                    </div>
                  ))}
                  {data.upcoming_deadlines.slice(0, 4).map((t) => (
                    <div key={t.id} className="sl-card-muted d-flex justify-content-between align-items-center py-2 px-3">
                      <div>
                        <div className="fw-semibold small">{t.title}</div>
                        <div className="text-muted" style={{ fontSize: "0.78rem" }}>{t.task_type} • {t.priority} priority</div>
                      </div>
                      <span className="sl-badge-teal">{t.due_date ? new Date(t.due_date).toLocaleDateString() : "No due date"}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {isVisible("recent_work") && (
          <div className="col-lg-6">
            <div className="sl-card h-100">
              <h2 className="h5 mb-3">Recent Notes &amp; DOCSTUDIO Files</h2>
              {data.recent_notes.length === 0 && data.recent_documents.length === 0 ? (
                <p className="text-muted small mb-0">Create a Smart Note or open DOCSTUDIO to start building your workspace.</p>
              ) : (
                <div className="d-flex flex-column gap-2">
                  {data.recent_notes.slice(0, 3).map((n) => (
                    <Link key={n.id} to="/notes" className="sl-card-muted text-decoration-none d-flex justify-content-between py-2 px-3" style={{ color: "var(--sl-text)" }}>
                      <span className="small fw-semibold">{n.title}</span>
                      <span className="sl-badge-teal">Note</span>
                    </Link>
                  ))}
                  {data.recent_documents.slice(0, 3).map((d) => (
                    <Link
                      key={d.id}
                      to={`/docstudio/${d.kind.toLowerCase()}`}
                      className="sl-card-muted text-decoration-none d-flex justify-content-between py-2 px-3"
                      style={{ color: "var(--sl-text)" }}
                    >
                      <span className="small fw-semibold">{d.title}</span>
                      <span className="sl-badge-gold">{d.kind}</span>
                    </Link>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {isVisible("quiz_and_weak_topics") && (
          <div className="col-lg-6">
            <div className="sl-card h-100">
              <div className="d-flex justify-content-between align-items-center mb-3">
                <h2 className="h5 mb-0">Recent Quiz Results &amp; Focus Topics</h2>
                <Link to="/analytics" className="small text-decoration-none" style={{ color: "var(--sl-teal)" }}>Learning DNA</Link>
              </div>
              {data.recent_quiz_results.length === 0 ? (
                <p className="text-muted small mb-0">Complete a practice quiz in Quiz Arena to view real score trends and topic insights.</p>
              ) : (
                <div className="d-flex flex-column gap-2">
                  {data.recent_quiz_results.map((q) => (
                    <div key={q.id} className="sl-card-muted d-flex justify-content-between py-2 px-3">
                      <span className="small fw-semibold">{q.quiz_title}</span>
                      <span className="sl-badge-teal">{q.score} / {q.max_score}</span>
                    </div>
                  ))}
                  {data.weak_topics.length > 0 && (
                    <div className="mt-2 small text-muted">
                      Needs focus: {data.weak_topics.map((wt) => `${wt.subject} (${wt.accuracy_percent}%)`).join(", ")}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
