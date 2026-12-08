import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Copy, Download, Maximize2, Plus, Presentation, Trash2 } from "lucide-react";
import apiClient from "../../services/apiClient";
import { pushToast } from "../../store/uiSlice";

export default function PPTStudioPage() {
  const dispatch = useDispatch();
  const [decks, setDecks] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [activeDeck, setActiveDeck] = useState(null);
  const [slideIdx, setSlideIdx] = useState(0);
  const [presentMode, setPresentMode] = useState(false);

  const loadAll = async () => {
    const [dRes, tRes] = await Promise.all([
      apiClient.get("/docstudio/ppt/"),
      apiClient.get("/docstudio/ppt/templates/"),
    ]);
    const list = dRes.data.results || dRes.data || [];
    setDecks(list);
    setTemplates(tRes.data || []);
    if (list.length && !activeDeck) setActiveDeck(list[0]);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const createDeck = async (tplId = "seminar") => {
    const res = await apiClient.post("/docstudio/ppt/", {
      title: `${tplId.replace("_", " ").toUpperCase()} Presentation`,
      template_type: tplId,
    });
    setDecks([res.data, ...decks]);
    setActiveDeck(res.data);
    setSlideIdx(0);
  };

  const saveDeck = async (nextDeck = activeDeck) => {
    if (!nextDeck) return;
    const res = await apiClient.patch(`/docstudio/ppt/${nextDeck.id}/`, {
      title: nextDeck.title,
      theme_name: nextDeck.theme_name,
      slides: nextDeck.slides,
    });
    setActiveDeck(res.data);
    dispatch(pushToast({ type: "success", message: "Presentation saved." }));
  };

  const updateSlide = (field, val) => {
    if (!activeDeck) return;
    const slides = activeDeck.slides.map((s, i) => (i === slideIdx ? { ...s, [field]: val } : s));
    setActiveDeck({ ...activeDeck, slides });
  };

  const addSlide = () => {
    const nextSlides = [...(activeDeck.slides || []), { layout: "title_content", title: "New Slide", body: "• Key point", notes: "" }];
    setActiveDeck({ ...activeDeck, slides: nextSlides });
    setSlideIdx(nextSlides.length - 1);
  };

  const duplicateSlide = () => {
    const cur = activeDeck.slides[slideIdx];
    const nextSlides = [...activeDeck.slides];
    nextSlides.splice(slideIdx + 1, 0, { ...cur, title: `${cur.title} (Copy)` });
    setActiveDeck({ ...activeDeck, slides: nextSlides });
    setSlideIdx(slideIdx + 1);
  };

  const removeSlide = () => {
    if (activeDeck.slides.length <= 1) return;
    const nextSlides = activeDeck.slides.filter((_, i) => i !== slideIdx);
    setActiveDeck({ ...activeDeck, slides: nextSlides });
    setSlideIdx(Math.max(0, slideIdx - 1));
  };

  const exportFile = async (kind) => {
    if (!activeDeck) return;
    await saveDeck();
    const res = await apiClient.get(`/docstudio/ppt/${activeDeck.id}/export_${kind}/`, { responseType: "blob" });
    const url = window.URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${activeDeck.title || "deck"}.${kind}`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const curSlide = activeDeck?.slides?.[slideIdx];

  if (presentMode && curSlide) {
    return (
      <div
        className="position-fixed top-0 start-0 w-100 h-100 d-flex flex-column justify-content-between p-5"
        style={{ backgroundColor: "#10233D", color: "#FAF7F2", zIndex: 2000 }}
      >
        <div className="d-flex justify-content-between align-items-center">
          <span className="small opacity-75">{activeDeck.title} — Slide {slideIdx + 1} / {activeDeck.slides.length}</span>
          <button type="button" className="btn btn-outline-light btn-sm" onClick={() => setPresentMode(false)}>Exit Fullscreen</button>
        </div>
        <div className="my-auto mx-auto" style={{ maxWidth: 900 }}>
          <h1 className="display-4 text-white mb-4">{curSlide.title}</h1>
          <div style={{ whiteSpace: "pre-wrap", fontSize: "1.4rem", lineHeight: 1.7 }}>{curSlide.body}</div>
        </div>
        <div className="d-flex justify-content-center gap-3">
          <button type="button" className="btn btn-outline-light btn-sm" disabled={slideIdx === 0} onClick={() => setSlideIdx((i) => i - 1)}>Previous</button>
          <button type="button" className="btn btn-light btn-sm" disabled={slideIdx >= activeDeck.slides.length - 1} onClick={() => setSlideIdx((i) => i + 1)}>Next</button>
        </div>
      </div>
    );
  }

  return (
    <div className="row g-3">
      <div className="col-lg-4">
        <div className="sl-card d-flex flex-column gap-3">
          <h1 className="h5 mb-0 d-flex align-items-center gap-2"><Presentation size={18} style={{ color: "var(--sl-teal)" }} /> PPT Studio</h1>
          <div className="d-flex flex-wrap gap-1">
            {templates.map((t) => (
              <button key={t.id} type="button" className="sl-btn-outline btn-sm py-0 px-2" style={{ fontSize: "0.75rem" }} onClick={() => createDeck(t.id)}>
                + {t.name}
              </button>
            ))}
          </div>
          <div className="d-flex flex-column gap-2">
            {decks.map((d) => (
              <button
                key={d.id}
                type="button"
                onClick={() => { setActiveDeck(d); setSlideIdx(0); }}
                className="btn btn-sm text-start p-2 border"
                style={{
                  backgroundColor: activeDeck?.id === d.id ? "var(--sl-teal-soft)" : "var(--sl-surface-muted)",
                  color: "var(--sl-text)",
                }}
              >
                <div className="fw-semibold">{d.title}</div>
                <div className="text-muted" style={{ fontSize: "0.74rem" }}>{d.slides?.length || 0} slides</div>
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="col-lg-8">
        {!activeDeck || !curSlide ? (
          <div className="sl-card text-center py-5 text-muted">Choose a template above to create a presentation.</div>
        ) : (
          <div className="sl-card d-flex flex-column gap-3">
            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
              <input className="form-control form-control-sm fw-semibold w-auto" value={activeDeck.title} onChange={(e) => setActiveDeck({ ...activeDeck, title: e.target.value })} />
              <div className="d-flex flex-wrap gap-1">
                <button type="button" className="sl-btn-primary btn-sm" onClick={() => saveDeck()}>Save</button>
                <button type="button" className="sl-btn-outline btn-sm" onClick={() => setPresentMode(true)}><Maximize2 size={14} /> Present</button>
                <button type="button" className="sl-btn-outline btn-sm" onClick={() => exportFile("pptx")}><Download size={14} /> PPTX</button>
                <button type="button" className="sl-btn-outline btn-sm" onClick={() => exportFile("pdf")}><Download size={14} /> PDF</button>
              </div>
            </div>

            <div className="d-flex flex-wrap gap-2 align-items-center">
              {activeDeck.slides.map((s, idx) => (
                <button key={idx} type="button" className={idx === slideIdx ? "sl-btn-primary btn-sm py-0 px-2" : "sl-btn-outline btn-sm py-0 px-2"} onClick={() => setSlideIdx(idx)}>
                  Slide {idx + 1}
                </button>
              ))}
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={addSlide}><Plus size={13} /> Slide</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={duplicateSlide}><Copy size={13} /> Duplicate</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2 text-danger" onClick={removeSlide}><Trash2 size={13} /></button>
            </div>

            <div className="p-4 rounded border" style={{ backgroundColor: "#10233D", color: "#FAF7F2", minHeight: 240 }}>
              <input
                className="form-control form-control-lg mb-3 border-0"
                style={{ backgroundColor: "rgba(255,255,255,0.1)", color: "#fff" }}
                value={curSlide.title}
                onChange={(e) => updateSlide("title", e.target.value)}
              />
              <textarea
                className="form-control border-0"
                rows={5}
                style={{ backgroundColor: "rgba(255,255,255,0.08)", color: "#fff" }}
                value={curSlide.body}
                onChange={(e) => updateSlide("body", e.target.value)}
              />
            </div>

            <div>
              <label className="form-label small fw-semibold">Speaker Notes</label>
              <textarea className="form-control form-control-sm" rows={2} value={curSlide.notes || ""} onChange={(e) => updateSlide("notes", e.target.value)} />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
