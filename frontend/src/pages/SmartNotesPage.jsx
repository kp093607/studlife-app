import React, { useEffect, useRef, useState } from "react";
import { useDispatch } from "react-redux";
import DOMPurify from "dompurify";
import { Archive, Download, History, Pin, Plus, Printer, Trash2 } from "lucide-react";
import { useDebounce } from "../hooks/useDebounce";
import apiClient, { extractErrorMessage } from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

export default function SmartNotesPage() {
  const dispatch = useDispatch();
  const [notes, setNotes] = useState([]);
  const [folders, setFolders] = useState([]);
  const [activeNote, setActiveNote] = useState(null);
  const [search, setSearch] = useState("");
  const [showArchived, setShowArchived] = useState(false);
  const [saveStatus, setSaveStatus] = useState("Saved");
  const [versions, setVersions] = useState([]);
  const [showVersions, setShowVersions] = useState(false);
  const [newFolderName, setNewFolderName] = useState("");
  const editorRef = useRef(null);
  const debouncedTitle = useDebounce(activeNote?.title || "", 900);
  const debouncedHtml = useDebounce(activeNote?.content_html || "", 900);

  const loadAll = async () => {
    const [nRes, fRes] = await Promise.all([
      apiClient.get("/notes/items/", { params: { is_archived: showArchived, search: search || undefined } }),
      apiClient.get("/notes/folders/"),
    ]);
    const list = nRes.data.results || nRes.data || [];
    setNotes(list);
    setFolders(fRes.data.results || fRes.data || []);
    if (list.length && !activeNote) {
      setActiveNote(list[0]);
    }
  };

  useEffect(() => {
    loadAll();
  }, [showArchived, search]);

  useEffect(() => {
    if (editorRef.current && activeNote && editorRef.current.innerHTML !== activeNote.content_html) {
      editorRef.current.innerHTML = DOMPurify.sanitize(activeNote.content_html || "");
    }
  }, [activeNote?.id]);

  // Autosave without silently losing content on failure
  useEffect(() => {
    if (!activeNote?.id || saveStatus !== "Unsaved changes...") return;
    let cancelled = false;
    setSaveStatus("Saving...");
    apiClient
      .patch(`/notes/items/${activeNote.id}/`, {
        title: activeNote.title,
        subject_name: activeNote.subject_name,
        folder: activeNote.folder,
        content_html: DOMPurify.sanitize(activeNote.content_html || ""),
      })
      .then((res) => {
        if (!cancelled) {
          setSaveStatus("Saved");
          setNotes((prev) => prev.map((n) => (n.id === res.data.id ? res.data : n)));
        }
      })
      .catch(() => {
        if (!cancelled) {
          setSaveStatus("Save failed — changes kept locally in editor");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [debouncedTitle, debouncedHtml]);

  const createNote = async () => {
    try {
      const res = await apiClient.post("/notes/items/", {
        title: "Untitled Study Note",
        subject_name: "",
        content_html: "<p>Start writing your study note here...</p>",
      });
      setNotes([res.data, ...notes]);
      setActiveNote(res.data);
      setSaveStatus("Saved");
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const createFolder = async (e) => {
    e.preventDefault();
    if (!newFolderName.trim()) return;
    const res = await apiClient.post("/notes/folders/", { name: newFolderName.trim() });
    setFolders([...folders, res.data]);
    setNewFolderName("");
  };

  const execFormat = (cmd, value = null) => {
    document.execCommand(cmd, false, value);
    if (editorRef.current && activeNote) {
      setActiveNote({ ...activeNote, content_html: editorRef.current.innerHTML });
      setSaveStatus("Unsaved changes...");
    }
  };

  const toggleFlag = async (field) => {
    if (!activeNote) return;
    const nextVal = !activeNote[field];
    const res = await apiClient.patch(`/notes/items/${activeNote.id}/`, { [field]: nextVal });
    setActiveNote(res.data);
    loadAll();
  };

  const loadVersions = async () => {
    if (!activeNote) return;
    const res = await apiClient.get(`/notes/items/${activeNote.id}/versions/`);
    setVersions(res.data || []);
    setShowVersions((s) => !s);
  };

  const exportPdf = async () => {
    if (!activeNote) return;
    const res = await apiClient.get(`/notes/items/${activeNote.id}/export_pdf/`, { responseType: "blob" });
    const url = window.URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${activeNote.title || "note"}.pdf`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const deleteNote = async (id) => {
    await apiClient.delete(`/notes/items/${id}/`);
    const remaining = notes.filter((n) => n.id !== id);
    setNotes(remaining);
    setActiveNote(remaining[0] || null);
  };

  return (
    <div className="row g-3">
      <div className="col-lg-4">
        <div className="sl-card d-flex flex-column gap-3">
          <div className="d-flex justify-content-between align-items-center">
            <h1 className="h5 mb-0">Smart Notes</h1>
            <button type="button" className="sl-btn-primary btn-sm" onClick={createNote}>
              <Plus size={14} /> New Note
            </button>
          </div>
          <input className="form-control form-control-sm" placeholder="Search notes..." value={search} onChange={(e) => setSearch(e.target.value)} />
          <div className="d-flex justify-content-between align-items-center small">
            <button type="button" className="btn btn-link btn-sm p-0" onClick={() => setShowArchived((a) => !a)}>
              {showArchived ? "Show Active Notes" : "Show Archived Notes"}
            </button>
            <span className="text-muted">{notes.length} note(s)</span>
          </div>

          <form onSubmit={createFolder} className="d-flex gap-1">
            <input className="form-control form-control-sm" placeholder="New subject folder..." value={newFolderName} onChange={(e) => setNewFolderName(e.target.value)} />
            <button type="submit" className="sl-btn-outline btn-sm">Add</button>
          </form>

          <div className="d-flex flex-column gap-2" style={{ maxHeight: 420, overflowY: "auto" }}>
            {notes.map((n) => (
              <button
                key={n.id}
                type="button"
                onClick={() => {
                  setActiveNote(n);
                  setSaveStatus("Saved");
                  setShowVersions(false);
                }}
                className="btn btn-sm text-start p-2 border"
                style={{
                  backgroundColor: activeNote?.id === n.id ? "var(--sl-teal-soft)" : "var(--sl-surface-muted)",
                  color: "var(--sl-text)",
                }}
              >
                <div className="d-flex justify-content-between">
                  <span className="fw-semibold text-truncate">{n.title}</span>
                  {n.is_pinned && <Pin size={13} style={{ color: "var(--sl-gold)" }} />}
                </div>
                <div className="text-muted" style={{ fontSize: "0.74rem" }}>{n.subject_name || "No subject"} • v{n.version_number}</div>
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="col-lg-8">
        {!activeNote ? (
          <div className="sl-card text-center py-5 text-muted">Select a note or click &ldquo;New Note&rdquo; to start capturing ideas.</div>
        ) : (
          <div className="sl-card d-flex flex-column gap-3">
            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
              <span className={`small ${saveStatus.includes("failed") ? "text-danger fw-semibold" : "text-muted"}`}>{saveStatus}</span>
              <div className="d-flex flex-wrap gap-1">
                <button type="button" className="sl-btn-outline btn-sm py-1 px-2" onClick={() => toggleFlag("is_pinned")} title="Pin note">
                  <Pin size={14} /> {activeNote.is_pinned ? "Pinned" : "Pin"}
                </button>
                <button type="button" className="sl-btn-outline btn-sm py-1 px-2" onClick={() => toggleFlag("is_archived")} title="Archive note">
                  <Archive size={14} /> {activeNote.is_archived ? "Unarchive" : "Archive"}
                </button>
                <button type="button" className="sl-btn-outline btn-sm py-1 px-2" onClick={loadVersions}>
                  <History size={14} /> History
                </button>
                <button type="button" className="sl-btn-outline btn-sm py-1 px-2" onClick={exportPdf}>
                  <Download size={14} /> PDF
                </button>
                <button type="button" className="sl-btn-outline btn-sm py-1 px-2" onClick={() => window.print()}>
                  <Printer size={14} /> Print
                </button>
                <button type="button" className="sl-btn-outline btn-sm py-1 px-2 text-danger" onClick={() => deleteNote(activeNote.id)}>
                  <Trash2 size={14} />
                </button>
              </div>
            </div>

            <div className="row g-2">
              <div className="col-md-6">
                <input
                  className="form-control fw-semibold"
                  value={activeNote.title}
                  onChange={(e) => {
                    setActiveNote({ ...activeNote, title: e.target.value });
                    setSaveStatus("Unsaved changes...");
                  }}
                />
              </div>
              <div className="col-md-3">
                <input
                  className="form-control"
                  placeholder="Subject"
                  value={activeNote.subject_name || ""}
                  onChange={(e) => {
                    setActiveNote({ ...activeNote, subject_name: e.target.value });
                    setSaveStatus("Unsaved changes...");
                  }}
                />
              </div>
              <div className="col-md-3">
                <select
                  className="form-select"
                  value={activeNote.folder || ""}
                  onChange={(e) => {
                    setActiveNote({ ...activeNote, folder: e.target.value || null });
                    setSaveStatus("Unsaved changes...");
                  }}
                >
                  <option value="">No Folder</option>
                  {folders.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                </select>
              </div>
            </div>

            {/* Formatting Toolbar */}
            <div className="sl-card-muted py-1 px-2 d-flex flex-wrap gap-1">
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => execFormat("formatBlock", "H2")}>H2</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => execFormat("formatBlock", "P")}>Body</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2 fw-bold" onClick={() => execFormat("bold")}>B</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2 fst-italic" onClick={() => execFormat("italic")}>I</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => execFormat("insertUnorderedList")}>• List</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => execFormat("insertOrderedList")}>1. List</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => execFormat("formatBlock", "PRE")}>Code Block</button>
            </div>

            <div
              ref={editorRef}
              contentEditable
              suppressContentEditableWarning
              className="form-control p-3"
              style={{ minHeight: 320, overflowY: "auto" }}
              onInput={(e) => {
                setActiveNote({ ...activeNote, content_html: e.currentTarget.innerHTML });
                setSaveStatus("Unsaved changes...");
              }}
            />

            {showVersions && (
              <div className="sl-card-muted">
                <div className="fw-semibold small mb-2">Version History</div>
                {versions.map((v) => (
                  <div key={v.id} className="d-flex justify-content-between align-items-center py-1 border-bottom small">
                    <span>v{v.version_number} — {v.title} ({new Date(v.created_at).toLocaleString()})</span>
                    <button
                      type="button"
                      className="btn btn-link btn-sm p-0"
                      onClick={() => {
                        setActiveNote({ ...activeNote, title: v.title, content_html: v.content_html });
                        if (editorRef.current) editorRef.current.innerHTML = DOMPurify.sanitize(v.content_html || "");
                        setSaveStatus("Unsaved changes...");
                      }}
                    >
                      Restore
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
