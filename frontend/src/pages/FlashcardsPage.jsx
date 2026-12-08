import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Layers, Plus, RotateCw, Sparkles } from "lucide-react";
import apiClient, { extractErrorMessage } from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

export default function FlashcardsPage() {
  const dispatch = useDispatch();
  const [decks, setDecks] = useState([]);
  const [activeDeck, setActiveDeck] = useState(null);
  const [cards, setCards] = useState([]);
  const [notes, setNotes] = useState([]);
  const [deckForm, setDeckForm] = useState({ title: "", subject_name: "" });
  const [cardForm, setCardForm] = useState({ front_text: "", back_text: "", hint: "" });
  const [selectedNoteId, setSelectedNoteId] = useState("");
  const [practiceMode, setPracticeMode] = useState(false);
  const [dueQueue, setDueQueue] = useState([]);
  const [flipped, setFlipped] = useState(false);

  const loadDecks = async () => {
    const res = await apiClient.get("/flashcards/decks/");
    const list = res.data.results || res.data || [];
    setDecks(list);
    if (list.length && !activeDeck) setActiveDeck(list[0]);
  };

  const loadCards = async (deckId) => {
    if (!deckId) return;
    const res = await apiClient.get("/flashcards/cards/", { params: { deck: deckId } });
    setCards(res.data.results || res.data || []);
  };

  useEffect(() => {
    loadDecks();
    apiClient.get("/notes/items/").then((r) => setNotes(r.data.results || r.data || [])).catch(() => {});
  }, []);

  useEffect(() => {
    if (activeDeck) loadCards(activeDeck.id);
  }, [activeDeck?.id]);

  const createDeck = async (e) => {
    e.preventDefault();
    const res = await apiClient.post("/flashcards/decks/", deckForm);
    setDecks([res.data, ...decks]);
    setActiveDeck(res.data);
    setDeckForm({ title: "", subject_name: "" });
  };

  const addCard = async (e) => {
    e.preventDefault();
    if (!activeDeck) return;
    const res = await apiClient.post("/flashcards/cards/", { ...cardForm, deck: activeDeck.id });
    setCards([...cards, res.data]);
    setCardForm({ front_text: "", back_text: "", hint: "" });
    loadDecks();
  };

  const generateFromNote = async () => {
    if (!activeDeck || !selectedNoteId) return;
    try {
      const res = await apiClient.post(`/flashcards/decks/${activeDeck.id}/generate_from_note/`, { note_id: selectedNoteId });
      dispatch(pushToast({ type: "success", message: `Generated ${res.data.length} flashcard(s) from note.` }));
      loadCards(activeDeck.id);
      loadDecks();
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const startPractice = async () => {
    if (!activeDeck) return;
    const res = await apiClient.get("/flashcards/cards/due/", { params: { deck: activeDeck.id } });
    const queue = res.data || [];
    if (!queue.length) {
      dispatch(pushToast({ type: "info", message: "No cards due right now in this deck!" }));
      return;
    }
    setDueQueue(queue);
    setFlipped(false);
    setPracticeMode(true);
  };

  const submitReview = async (quality) => {
    const current = dueQueue[0];
    if (!current) return;
    await apiClient.post(`/flashcards/cards/${current.id}/review/`, { quality });
    const nextQueue = dueQueue.slice(1);
    setDueQueue(nextQueue);
    setFlipped(false);
    if (!nextQueue.length) {
      setPracticeMode(false);
      dispatch(pushToast({ type: "success", message: "Spaced repetition review session complete!" }));
      loadCards(activeDeck.id);
      loadDecks();
    }
  };

  return (
    <div className="row g-3">
      <div className="col-lg-4">
        <div className="sl-card d-flex flex-column gap-3">
          <h1 className="h5 mb-0 d-flex align-items-center gap-2">
            <Layers size={18} style={{ color: "var(--sl-teal)" }} /> Flashcard Decks
          </h1>
          <form onSubmit={createDeck} className="d-flex flex-column gap-2">
            <input className="form-control form-control-sm" required placeholder="Deck title" value={deckForm.title} onChange={(e) => setDeckForm({ ...deckForm, title: e.target.value })} />
            <div className="d-flex gap-2">
              <input className="form-control form-control-sm" placeholder="Subject" value={deckForm.subject_name} onChange={(e) => setDeckForm({ ...deckForm, subject_name: e.target.value })} />
              <button type="submit" className="sl-btn-primary btn-sm text-nowrap"><Plus size={14} /> Create</button>
            </div>
          </form>

          <div className="d-flex flex-column gap-2">
            {decks.map((d) => (
              <button
                key={d.id}
                type="button"
                onClick={() => {
                  setActiveDeck(d);
                  setPracticeMode(false);
                }}
                className="btn btn-sm text-start p-2 border"
                style={{
                  backgroundColor: activeDeck?.id === d.id ? "var(--sl-teal-soft)" : "var(--sl-surface-muted)",
                  color: "var(--sl-text)",
                }}
              >
                <div className="d-flex justify-content-between">
                  <span className="fw-semibold">{d.title}</span>
                  <span className="sl-badge-gold">{d.due_count} due</span>
                </div>
                <div className="text-muted" style={{ fontSize: "0.75rem" }}>{d.subject_name || "General"} • {d.card_count} card(s)</div>
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="col-lg-8">
        {!activeDeck ? (
          <div className="sl-card text-center py-5 text-muted">Create or select a flashcard deck.</div>
        ) : practiceMode && dueQueue.length > 0 ? (
          <div className="sl-card text-center py-4 px-3">
            <div className="small text-muted mb-3">{dueQueue.length} card(s) remaining in queue</div>
            <div
              className="sl-card-muted p-5 mx-auto mb-4"
              style={{ maxWidth: 560, minHeight: 200, cursor: "pointer" }}
              onClick={() => setFlipped((f) => !f)}
            >
              <div className="small text-uppercase text-muted mb-2">{flipped ? "Answer (Back)" : "Prompt (Front)"}</div>
              <div className="h4 mb-2">{flipped ? dueQueue[0].back_text : dueQueue[0].front_text}</div>
              {!flipped && dueQueue[0].hint && <div className="small text-muted">Hint: {dueQueue[0].hint}</div>}
              <div className="small mt-3" style={{ color: "var(--sl-teal)" }}><RotateCw size={13} /> Click card to flip</div>
            </div>
            {flipped && (
              <div className="d-flex flex-wrap justify-content-center gap-2">
                <button type="button" className="btn btn-outline-danger btn-sm" onClick={() => submitReview(1)}>Again (1d)</button>
                <button type="button" className="btn btn-outline-warning btn-sm" onClick={() => submitReview(3)}>Hard</button>
                <button type="button" className="sl-btn-primary btn-sm" onClick={() => submitReview(4)}>Good</button>
                <button type="button" className="btn btn-success btn-sm" onClick={() => submitReview(5)}>Easy</button>
              </div>
            )}
          </div>
        ) : (
          <div className="sl-card d-flex flex-column gap-3">
            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
              <div>
                <h2 className="h5 mb-0">{activeDeck.title}</h2>
                <div className="small text-muted">SM-2 Spaced Repetition Enabled</div>
              </div>
              <button type="button" className="sl-btn-primary btn-sm" onClick={startPractice}>
                Practice Due ({activeDeck.due_count})
              </button>
            </div>

            <div className="sl-card-muted d-flex flex-wrap gap-2 align-items-center">
              <select className="form-select form-select-sm flex-grow-1" value={selectedNoteId} onChange={(e) => setSelectedNoteId(e.target.value)}>
                <option value="">Generate cards from a Smart Note...</option>
                {notes.map((n) => <option key={n.id} value={n.id}>{n.title}</option>)}
              </select>
              <button type="button" className="sl-btn-outline btn-sm d-inline-flex align-items-center gap-1" onClick={generateFromNote}>
                <Sparkles size={14} /> Extract Cards
              </button>
            </div>

            <form onSubmit={addCard} className="row g-2">
              <div className="col-md-5">
                <input className="form-control form-control-sm" required placeholder="Front (Question / Term)" value={cardForm.front_text} onChange={(e) => setCardForm({ ...cardForm, front_text: e.target.value })} />
              </div>
              <div className="col-md-5">
                <input className="form-control form-control-sm" required placeholder="Back (Answer / Definition)" value={cardForm.back_text} onChange={(e) => setCardForm({ ...cardForm, back_text: e.target.value })} />
              </div>
              <div className="col-md-2">
                <button type="submit" className="sl-btn-primary btn-sm w-100">Add Card</button>
              </div>
            </form>

            <div className="d-flex flex-column gap-2">
              {cards.map((c) => (
                <div key={c.id} className="sl-card-muted py-2 px-3 d-flex justify-content-between align-items-start gap-2">
                  <div>
                    <div className="fw-semibold small">{c.front_text}</div>
                    <div className="text-muted small">{c.back_text}</div>
                  </div>
                  <span className={c.is_due ? "sl-badge-gold" : "sl-badge-teal"}>
                    {c.is_due ? "Due now" : `Next in ${c.interval_days}d`}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
