import React, { useEffect, useState } from "react";
import { Bar, Line } from "react-chartjs-2";
import {
  BarElement, CategoryScale, Chart as ChartJS, Legend, LinearScale,
  LineElement, PointElement, Tooltip,
} from "chart.js";
import { Award, BarChart3, Plus, Trophy } from "lucide-react";
import apiClient from "../services/apiClient";

ChartJS.register(BarElement, CategoryScale, LinearScale, LineElement, PointElement, Tooltip, Legend);

export default function AnalyticsPage() {
  const [dna, setDna] = useState(null);
  const [gamification, setGamification] = useState(null);
  const [certs, setCerts] = useState([]);
  const [certForm, setCertForm] = useState({ title: "", issuer: "", issued_date: "" });

  const loadAll = async () => {
    const [dRes, gRes, cRes] = await Promise.all([
      apiClient.get("/analytics/learning-dna/"),
      apiClient.get("/gamification/summary/"),
      apiClient.get("/gamification/certificates/"),
    ]);
    setDna(dRes.data);
    setGamification(gRes.data);
    setCerts(cRes.data.results || cRes.data || []);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const addCert = async (e) => {
    e.preventDefault();
    const payload = { ...certForm };
    if (!payload.issued_date) delete payload.issued_date;
    await apiClient.post("/gamification/certificates/", payload);
    setCertForm({ title: "", issuer: "", issued_date: "" });
    loadAll();
  };

  if (!dna || !gamification) return <div className="sl-card">Loading Learning DNA...</div>;

  return (
    <div className="d-flex flex-column gap-4">
      <div className="sl-card d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div>
          <h1 className="h3 mb-0 d-flex align-items-center gap-2"><BarChart3 size={20} style={{ color: "var(--sl-teal)" }} /> Learning DNA &amp; Achievement Wallet</h1>
          <p className="text-muted small mb-0">Calculated exclusively from your verified quizzes, exams, flashcards, and study sessions.</p>
        </div>
        <span className="sl-badge-gold d-inline-flex align-items-center gap-1">
          <Trophy size={15} /> Level {gamification.level} • {gamification.total_xp} XP
        </span>
      </div>

      <div className="row g-3">
        <div className="col-lg-6">
          <div className="sl-card h-100">
            <h2 className="h6 mb-3">7-Day Study Consistency (Minutes)</h2>
            <div style={{ height: 240 }}>
              <Bar
                data={{
                  labels: dna.study_consistency_7d.map((d) => d.date.slice(5)),
                  datasets: [{ label: "Minutes Studied", data: dna.study_consistency_7d.map((d) => d.minutes), backgroundColor: "#1B7A78" }],
                }}
                options={{ maintainAspectRatio: false }}
              />
            </div>
          </div>
        </div>

        <div className="col-lg-6">
          <div className="sl-card h-100">
            <h2 className="h6 mb-3">Quiz Accuracy Trend (%)</h2>
            {dna.quiz_trend.length === 0 ? (
              <p className="text-muted small">Complete quizzes in Quiz Arena to plot your real score progression.</p>
            ) : (
              <div style={{ height: 240 }}>
                <Line
                  data={{
                    labels: dna.quiz_trend.map((q) => q.title.slice(0, 14)),
                    datasets: [{ label: "Score %", data: dna.quiz_trend.map((q) => q.score_percent), borderColor: "#C29132", tension: 0.25 }],
                  }}
                  options={{ maintainAspectRatio: false }}
                />
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="row g-3">
        <div className="col-lg-6">
          <div className="sl-card h-100">
            <h2 className="h6 mb-2">Subject Accuracy Breakdown</h2>
            {dna.subject_breakdown.length === 0 ? (
              <p className="text-muted small mb-0">Not enough quiz data yet (minimum {dna.sufficient_topic_threshold} answered questions per subject needed to classify strengths/weaknesses).</p>
            ) : (
              dna.subject_breakdown.map((s) => (
                <div key={s.subject} className="sl-card-muted py-2 px-3 mb-2 d-flex justify-content-between small">
                  <span>{s.subject} ({s.questions_answered} Qs)</span>
                  <span className="sl-badge-teal">{s.accuracy_percent}%</span>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="col-lg-6">
          <div className="sl-card h-100">
            <h2 className="h6 mb-2 d-flex align-items-center gap-2"><Award size={16} style={{ color: "var(--sl-gold)" }} /> Earned Badges &amp; Uploaded Certificates</h2>
            <div className="d-flex flex-wrap gap-2 mb-3">
              {gamification.badges.length === 0 ? (
                <span className="small text-muted">Complete activities to earn milestone badges.</span>
              ) : (
                gamification.badges.map((b) => <span key={b.id} className="sl-badge-gold">{b.badge_name}</span>)
              )}
            </div>
            <form onSubmit={addCert} className="row g-2 mb-2">
              <div className="col-md-5"><input className="form-control form-control-sm" required placeholder="Certificate Title" value={certForm.title} onChange={(e) => setCertForm({ ...certForm, title: e.target.value })} /></div>
              <div className="col-md-4"><input className="form-control form-control-sm" required placeholder="Issuer" value={certForm.issuer} onChange={(e) => setCertForm({ ...certForm, issuer: e.target.value })} /></div>
              <div className="col-md-3"><button type="submit" className="sl-btn-primary btn-sm w-100"><Plus size={13} /> Add</button></div>
            </form>
            {certs.map((c) => (
              <div key={c.id} className="small py-1 border-bottom">{c.title} — <span className="text-muted">{c.issuer}</span></div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
