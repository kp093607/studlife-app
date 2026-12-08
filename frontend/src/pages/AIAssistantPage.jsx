import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Bot, Flag, Plus, Send, ShieldAlert } from "lucide-react";
import apiClient, { extractErrorMessage } from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

export default function AIAssistantPage() {
  const dispatch = useDispatch();
  const [conversations, setConversations] = useState([]);
  const [activeConv, setActiveConv] = useState(null);
  const [notes, setNotes] = useState([]);
  const [prompt, setPrompt] = useState("");
  const [actionMode, setActionMode] = useState("ask");
  const [language, setLanguage] = useState("en");
  const [difficulty, setDifficulty] = useState("intermediate");
  const [selectedNoteId, setSelectedNoteId] = useState("");
  const [sourceText, setSourceText] = useState("");
  const [sending, setSending] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");

  const loadConversations = async () => {
    const res = await apiClient.get("/ai/conversations/", { params: searchTerm ? { search: searchTerm } : {} });
    const list = res.data.results || res.data || [];
    setConversations(list);
    if (list.length && !activeConv) setActiveConv(list[0]);
  };

  useEffect(() => {
    loadConversations();
    apiClient.get("/notes/items/").then((r) => setNotes(r.data.results || r.data || [])).catch(() => {});
  }, [searchTerm]);

  const createConversation = async () => {
    const res = await apiClient.post("/ai/conversations/", {
      title: `Study Session (${new Date().toLocaleTimeString()})`,
      language,
      difficulty_mode: difficulty,
    });
    setConversations([res.data, ...conversations]);
    setActiveConv(res.data);
  };

  const handleSend = async (e) => {
    e.preventDefault();
    if (!prompt.trim()) return;
    setSending(true);
    try {
      let conv = activeConv;
      if (!conv) {
        const created = await apiClient.post("/ai/conversations/", {
          title: prompt.slice(0, 60),
          language,
          difficulty_mode: difficulty,
        });
        conv = created.data;
      }
      const res = await apiClient.post(`/ai/conversations/${conv.id}/ask/`, {
        prompt,
        action_mode: actionMode,
        language,
        difficulty_mode: difficulty,
        note_id: selectedNoteId || null,
        source_text: sourceText,
      });
      const updatedMsgs = [...(conv.messages || []), res.data.user_message, res.data.assistant_message];
      const nextConv = { ...conv, messages: updatedMsgs };
      setActiveConv(nextConv);
      setConversations((prev) => [nextConv, ...prev.filter((c) => c.id !== conv.id)]);
      setPrompt("");
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    } finally {
      setSending(false);
    }
  };

  const reportAnswer = async (msgId) => {
    await apiClient.post("/ai/conversations/report_message/", { message_id: msgId, reason: "Student flagged inaccurate answer" });
    dispatch(pushToast({ type: "success", message: "Reported AI answer for review." }));
    setActiveConv((prev) => ({
      ...prev,
      messages: prev.messages.map((m) => (m.id === msgId ? { ...m, is_reported: true } : m)),
    }));
  };

  return (
    <div className="row g-3">
      <div className="col-lg-4">
        <div className="sl-card h-100 d-flex flex-column gap-3">
          <div className="d-flex justify-content-between align-items-center">
            <h1 className="h5 mb-0 d-flex align-items-center gap-2">
              <Bot size={18} style={{ color: "var(--sl-teal)" }} /> Study Conversations
            </h1>
            <button type="button" className="sl-btn-primary btn-sm" onClick={createConversation}>
              <Plus size={14} /> New
            </button>
          </div>
          <input
            type="search"
            className="form-control form-control-sm"
            placeholder="Search conversation history..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
          <div className="d-flex flex-column gap-2" style={{ maxHeight: 440, overflowY: "auto" }}>
            {conversations.map((c) => (
              <button
                key={c.id}
                type="button"
                onClick={() => setActiveConv(c)}
                className={`btn btn-sm text-start p-2 border ${activeConv?.id === c.id ? "border-info" : ""}`}
                style={{
                  backgroundColor: activeConv?.id === c.id ? "var(--sl-teal-soft)" : "var(--sl-surface-muted)",
                  color: "var(--sl-text)",
                }}
              >
                <div className="fw-semibold text-truncate">{c.title}</div>
                <div className="text-muted" style={{ fontSize: "0.74rem" }}>{c.language.toUpperCase()} • {c.difficulty_mode}</div>
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="col-lg-8">
        <div className="sl-card d-flex flex-column gap-3">
          <div className="d-flex flex-wrap gap-2 align-items-center justify-content-between border-bottom pb-2">
            <div className="d-flex flex-wrap gap-2">
              <select className="form-select form-select-sm w-auto" value={actionMode} onChange={(e) => setActionMode(e.target.value)}>
                <option value="ask">Ask Question</option>
                <option value="explain">Step-by-Step Explain</option>
                <option value="summarize">Summarize Material</option>
                <option value="short_notes">Generate Short Notes</option>
                <option value="generate_mcqs">Generate Practice MCQs</option>
                <option value="generate_flashcards">Generate Flashcards</option>
                <option value="explain_code">Explain Programming Code</option>
                <option value="revision_notes">Revision Notes</option>
              </select>
              <select className="form-select form-select-sm w-auto" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
              <select className="form-select form-select-sm w-auto" value={language} onChange={(e) => setLanguage(e.target.value)}>
                <option value="en">English</option>
                <option value="ta">Tamil</option>
                <option value="tanglish">Tanglish</option>
              </select>
              <select className="form-select form-select-sm w-auto" value={selectedNoteId} onChange={(e) => setSelectedNoteId(e.target.value)}>
                <option value="">Optional: Ground in Note</option>
                {notes.map((n) => (
                  <option key={n.id} value={n.id}>{n.title}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="sl-card-muted small d-flex align-items-center gap-2 py-2">
            <ShieldAlert size={16} style={{ color: "var(--sl-gold)" }} />
            <span>AI responses are clearly separated from verified source excerpts. Always verify key definitions against course notes.</span>
          </div>

          <div className="d-flex flex-column gap-3" style={{ minHeight: 280, maxHeight: 420, overflowY: "auto" }}>
            {!activeConv?.messages?.length ? (
              <div className="text-center text-muted py-5 small">Ask a concept question, paste code to explain, or select a Smart Note to summarize.</div>
            ) : (
              activeConv.messages.map((m) => (
                <div
                  key={m.id}
                  className="p-3 rounded"
                  style={{
                    backgroundColor: m.role === "user" ? "var(--sl-teal-soft)" : "var(--sl-surface-muted)",
                    alignSelf: m.role === "user" ? "flex-end" : "stretch",
                    maxWidth: m.role === "user" ? "85%" : "100%",
                  }}
                >
                  <div className="d-flex justify-content-between align-items-center mb-1">
                    <span className="fw-semibold small text-capitalize">{m.role === "user" ? "You" : `Assistant (${m.provider_used})`}</span>
                    {m.role === "assistant" && (
                      <button
                        type="button"
                        className="btn btn-link btn-sm p-0 text-muted"
                        disabled={m.is_reported}
                        onClick={() => reportAnswer(m.id)}
                      >
                        <Flag size={13} /> {m.is_reported ? "Reported" : "Report inaccuracy"}
                      </button>
                    )}
                  </div>
                  <div style={{ whiteSpace: "pre-wrap", fontSize: "0.92rem" }}>{m.content}</div>
                  {m.sources && m.sources.length > 0 && (
                    <div className="mt-2 pt-2 border-top small">
                      <strong>Verified Source Excerpts:</strong>
                      {m.sources.map((s, i) => (
                        <div key={i} className="text-muted mt-1">
                          • <em>{s.title}</em>: &ldquo;{s.excerpt?.slice(0, 140)}...&rdquo;
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>

          <form onSubmit={handleSend} className="d-flex flex-column gap-2">
            {(actionMode === "summarize" || actionMode === "generate_mcqs" || actionMode === "generate_flashcards") && (
              <textarea
                className="form-control form-control-sm"
                rows={2}
                placeholder="Optional: Paste study passage or excerpt here..."
                value={sourceText}
                onChange={(e) => setSourceText(e.target.value)}
              />
            )}
            <div className="d-flex gap-2">
              <textarea
                className="form-control"
                rows={2}
                placeholder="Ask an academic question or paste code..."
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
              />
              <button type="submit" className="sl-btn-primary px-3" disabled={sending}>
                <Send size={16} />
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
