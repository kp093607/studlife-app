import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Calendar, Check, Clock, Pause, Play, Plus, RotateCcw, Trash2 } from "lucide-react";
import apiClient from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export default function StudyPlannerPage() {
  const dispatch = useDispatch();
  const [tasks, setTasks] = useState([]);
  const [slots, setSlots] = useState([]);
  const [summary, setSummary] = useState({ total_minutes: 0, today_minutes: 0, study_streak_days: 0 });

  // Pomodoro state persisted on backend
  const [secondsLeft, setSecondsLeft] = useState(1500);
  const [isRunning, setIsRunning] = useState(false);
  const [pomoSubject, setPomoSubject] = useState("");
  const [mode, setMode] = useState("focus");

  const [taskForm, setTaskForm] = useState({ title: "", subject_name: "", task_type: "study", priority: "medium", due_date: "", reminder_at: "" });
  const [slotForm, setSlotForm] = useState({ day_of_week: 0, subject_name: "", start_time: "09:00", end_time: "10:00", location: "" });

  const loadAll = async () => {
    const [tRes, sRes, sumRes, pRes] = await Promise.all([
      apiClient.get("/planner/tasks/"),
      apiClient.get("/planner/timetable/"),
      apiClient.get("/planner/sessions/summary/"),
      apiClient.get("/planner/pomodoro/"),
    ]);
    setTasks(tRes.data.results || tRes.data || []);
    setSlots(sRes.data.results || sRes.data || []);
    setSummary(sumRes.data);
    setSecondsLeft(pRes.data.remaining_seconds ?? 1500);
    setPomoSubject(pRes.data.subject_name || "");
    setMode(pRes.data.mode || "focus");
    apiClient.post("/planner/tasks/dispatch_due_reminders/").catch(() => {});
  };

  useEffect(() => {
    loadAll();
  }, []);

  useEffect(() => {
    if (!isRunning) return undefined;
    const id = setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          clearInterval(id);
          setIsRunning(false);
          logPomodoroCompletion();
          return 1500;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(id);
  }, [isRunning]);

  const persistPomodoro = (nextSec, running, nextMode = mode) => {
    apiClient
      .patch("/planner/pomodoro/", {
        remaining_seconds: nextSec,
        is_running: running,
        mode: nextMode,
        subject_name: pomoSubject,
      })
      .catch(() => {});
  };

  const logPomodoroCompletion = async () => {
    const now = new Date();
    await apiClient.post("/planner/sessions/", {
      subject_name: pomoSubject || "Focused Study",
      session_mode: "pomodoro",
      duration_minutes: mode === "focus" ? 25 : 5,
      started_at: new Date(now.getTime() - 25 * 60000).toISOString(),
      ended_at: now.toISOString(),
      is_completed: true,
    });
    dispatch(pushToast({ type: "success", message: "Study session logged and XP awarded!" }));
    loadAll();
  };

  const addTask = async (e) => {
    e.preventDefault();
    const payload = { ...taskForm, timezone_name: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC" };
    if (!payload.due_date) delete payload.due_date;
    if (!payload.reminder_at) delete payload.reminder_at;
    await apiClient.post("/planner/tasks/", payload);
    setTaskForm({ title: "", subject_name: "", task_type: "study", priority: "medium", due_date: "", reminder_at: "" });
    loadAll();
  };

  const toggleTaskDone = async (t) => {
    await apiClient.patch(`/planner/tasks/${t.id}/`, { status: t.status === "completed" ? "todo" : "completed" });
    loadAll();
  };

  const deleteTask = async (id) => {
    await apiClient.delete(`/planner/tasks/${id}/`);
    loadAll();
  };

  const addSlot = async (e) => {
    e.preventDefault();
    await apiClient.post("/planner/timetable/", slotForm);
    setSlotForm({ ...slotForm, subject_name: "", location: "" });
    loadAll();
  };

  const mins = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const secs = String(secondsLeft % 60).padStart(2, "0");

  return (
    <div className="d-flex flex-column gap-4">
      <div className="row g-3">
        <div className="col-lg-5">
          <div className="sl-card h-100 text-center d-flex flex-column justify-content-between">
            <div>
              <div className="d-flex justify-content-between align-items-center mb-2">
                <span className="sl-badge-teal">Pomodoro Timer</span>
                <span className="sl-badge-gold">{summary.study_streak_days}d Streak</span>
              </div>
              <div className="display-3 fw-bold my-3" style={{ fontVariantNumeric: "tabular-nums" }}>
                {mins}:{secs}
              </div>
              <input
                className="form-control form-control-sm mb-3 text-center"
                placeholder="Subject for this focus session..."
                value={pomoSubject}
                onChange={(e) => setPomoSubject(e.target.value)}
              />
            </div>
            <div className="d-flex justify-content-center gap-2">
              <button
                type="button"
                className="sl-btn-primary btn-sm"
                onClick={() => {
                  const next = !isRunning;
                  setIsRunning(next);
                  persistPomodoro(secondsLeft, next);
                }}
              >
                {isRunning ? <><Pause size={14} /> Pause</> : <><Play size={14} /> {secondsLeft < 1500 ? "Resume" : "Start"}</>}
              </button>
              <button
                type="button"
                className="sl-btn-outline btn-sm"
                onClick={() => {
                  setIsRunning(false);
                  const resetSec = mode === "focus" ? 1500 : 300;
                  setSecondsLeft(resetSec);
                  persistPomodoro(resetSec, false);
                }}
              >
                <RotateCcw size={14} /> Reset
              </button>
              <button
                type="button"
                className="sl-btn-outline btn-sm"
                onClick={() => {
                  const nextMode = mode === "focus" ? "short_break" : "focus";
                  const sec = nextMode === "focus" ? 1500 : 300;
                  setMode(nextMode);
                  setIsRunning(false);
                  setSecondsLeft(sec);
                  persistPomodoro(sec, false, nextMode);
                }}
              >
                {mode === "focus" ? "Break (5m)" : "Focus (25m)"}
              </button>
            </div>
            <div className="small text-muted mt-3">Today: {summary.today_minutes} min • Total: {summary.total_minutes} min</div>
          </div>
        </div>

        <div className="col-lg-7">
          <div className="sl-card h-100">
            <h1 className="h5 mb-3 d-flex align-items-center gap-2"><Calendar size={18} style={{ color: "var(--sl-teal)" }} /> Study Tasks &amp; Deadlines</h1>
            <form onSubmit={addTask} className="row g-2 mb-3">
              <div className="col-md-5"><input className="form-control form-control-sm" required placeholder="Task or assignment title" value={taskForm.title} onChange={(e) => setTaskForm({ ...taskForm, title: e.target.value })} /></div>
              <div className="col-md-3"><input className="form-control form-control-sm" placeholder="Subject" value={taskForm.subject_name} onChange={(e) => setTaskForm({ ...taskForm, subject_name: e.target.value })} /></div>
              <div className="col-md-2">
                <select className="form-select form-select-sm" value={taskForm.priority} onChange={(e) => setTaskForm({ ...taskForm, priority: e.target.value })}>
                  <option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="urgent">Urgent</option>
                </select>
              </div>
              <div className="col-md-2"><button type="submit" className="sl-btn-primary btn-sm w-100"><Plus size={14} /> Add</button></div>
              <div className="col-md-6"><label className="small text-muted">Due Date</label><input type="datetime-local" className="form-control form-control-sm" value={taskForm.due_date} onChange={(e) => setTaskForm({ ...taskForm, due_date: e.target.value })} /></div>
              <div className="col-md-6"><label className="small text-muted">Reminder Alert</label><input type="datetime-local" className="form-control form-control-sm" value={taskForm.reminder_at} onChange={(e) => setTaskForm({ ...taskForm, reminder_at: e.target.value })} /></div>
            </form>

            <div className="d-flex flex-column gap-2" style={{ maxHeight: 260, overflowY: "auto" }}>
              {tasks.map((t) => (
                <div key={t.id} className="sl-card-muted py-2 px-3 d-flex justify-content-between align-items-center">
                  <div className="d-flex align-items-center gap-2">
                    <button type="button" className="btn btn-sm btn-outline-success py-0 px-1" onClick={() => toggleTaskDone(t)}><Check size={13} /></button>
                    <div>
                      <div className={`small fw-semibold ${t.status === "completed" ? "text-decoration-line-through text-muted" : ""}`}>{t.title}</div>
                      <div className="text-muted" style={{ fontSize: "0.74rem" }}>{t.subject_name || t.task_type} • {t.priority} {t.due_date ? `• Due ${new Date(t.due_date).toLocaleDateString()}` : ""}</div>
                    </div>
                  </div>
                  <button type="button" className="btn btn-link btn-sm text-danger p-0" onClick={() => deleteTask(t.id)}><Trash2 size={14} /></button>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Weekly Timetable */}
      <div className="sl-card">
        <h2 className="h5 mb-3 d-flex align-items-center gap-2"><Clock size={18} style={{ color: "var(--sl-teal)" }} /> Weekly Timetable</h2>
        <form onSubmit={addSlot} className="row g-2 mb-3">
          <div className="col-md-2">
            <select className="form-select form-select-sm" value={slotForm.day_of_week} onChange={(e) => setSlotForm({ ...slotForm, day_of_week: Number(e.target.value) })}>
              {DAYS.map((d, idx) => <option key={d} value={idx}>{d}</option>)}
            </select>
          </div>
          <div className="col-md-3"><input className="form-control form-control-sm" required placeholder="Subject" value={slotForm.subject_name} onChange={(e) => setSlotForm({ ...slotForm, subject_name: e.target.value })} /></div>
          <div className="col-md-2"><input type="time" className="form-control form-control-sm" value={slotForm.start_time} onChange={(e) => setSlotForm({ ...slotForm, start_time: e.target.value })} /></div>
          <div className="col-md-2"><input type="time" className="form-control form-control-sm" value={slotForm.end_time} onChange={(e) => setSlotForm({ ...slotForm, end_time: e.target.value })} /></div>
          <div className="col-md-2"><input className="form-control form-control-sm" placeholder="Room/Link" value={slotForm.location} onChange={(e) => setSlotForm({ ...slotForm, location: e.target.value })} /></div>
          <div className="col-md-1"><button type="submit" className="sl-btn-primary btn-sm w-100">Add</button></div>
        </form>

        <div className="row g-2">
          {DAYS.map((day, idx) => {
            const daySlots = slots.filter((s) => s.day_of_week === idx);
            return (
              <div className="col-md-4 col-xl" key={day}>
                <div className="sl-card-muted h-100 p-2">
                  <div className="fw-semibold small mb-2">{day}</div>
                  {daySlots.length === 0 ? (
                    <div className="text-muted" style={{ fontSize: "0.75rem" }}>Free</div>
                  ) : (
                    daySlots.map((s) => (
                      <div key={s.id} className="p-2 mb-1 rounded bg-body border" style={{ fontSize: "0.76rem" }}>
                        <div className="fw-semibold">{s.subject_name}</div>
                        <div className="text-muted">{s.start_time.slice(0, 5)}–{s.end_time.slice(0, 5)}</div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
