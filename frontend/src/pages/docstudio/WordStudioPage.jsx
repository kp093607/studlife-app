import React, { useEffect, useRef, useState } from "react";
import { useDispatch } from "react-redux";
import DOMPurify from "dompurify";
import { Download, FileText, Plus, Trash2, Upload } from "lucide-react";
import { useDebounce } from "../../hooks/useDebounce";
import apiClient, { extractErrorMessage } from "../../services/apiClient";
import { pushToast } from "../../store/uiSlice";

export default function WordStudioPage() {
  const dispatch = useDispatch();
  const [docs, setDocs] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [activeDoc, setActiveDoc] = useState(null);
  const [saveState, setSaveState] = useState("Saved");
  const editorRef = useRef(null);
  const debouncedTitle = useDebounce(activeDoc?.title || "", 900);
  const debouncedHtml = useDebounce(activeDoc?.content_html || "", 900);

  const loadAll = async () => {
    const [dRes, tRes] = await Promise.all([
      apiClient.get("/docstudio/word/"),
      apiClient.get("/docstudio/word/templates/"),
    ]);
    const list = dRes.data.results || dRes.data || [];
    setDocs(list);
    setTemplates(tRes.data || []);
    if (list.length && !activeDoc) setActiveDoc(list[0]);
  };

  useEffect(() => {
    loadAll();
  }, []);

  useEffect(() => {
    if (editorRef.current && activeDoc && editorRef.current.innerHTML !== activeDoc.content_html) {
      editorRef.current.innerHTML = DOMPurify.sanitize(activeDoc.content_html || "");
    }
  }, [activeDoc?.id]);

  useEffect(() => {
    if (!activeDoc?.id || saveState !== "Unsaved...") return;
    setSaveState("Saving...");
    apiClient
      .patch(`/docstudio/word/${activeDoc.id}/`, {
        title: activeDoc.title,
        content_html: DOMPurify.sanitize(activeDoc.content_html || ""),
        header_text: activeDoc.header_text,
        footer_text: activeDoc.footer_text,
        page_size: activeDoc.page_size,
      })
      .then((res) => {
        setSaveState("Saved");
        setDocs((prev) => prev.map((d) => (d.id === res.data.id ? res.data : d)));
      })
      .catch(() => setSaveState("Save failed — kept in editor"));
  }, [debouncedTitle, debouncedHtml]);

  const createFromTemplate = async (tpl = null) => {
    const res = await apiClient.post("/docstudio/word/", {
      title: tpl ? tpl.name : "Untitled Document",
      template_type: tpl ? tpl.id : "blank",
      content_html: tpl ? tpl.html : "<p>Start writing...</p>",
    });
    setDocs([res.data, ...docs]);
    setActiveDoc(res.data);
    setSaveState("Saved");
  };

  const handleImportDocx = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await apiClient.post("/docstudio/word/import_docx/", fd, { headers: { "Content-Type": "multipart/form-data" } });
      setDocs([res.data.document, ...docs]);
      setActiveDoc(res.data.document);
      if (res.data.warnings?.length) {
        dispatch(pushToast({ type: "info", message: res.data.warnings.join(" ") }));
      } else {
        dispatch(pushToast({ type: "success", message: "DOCX imported successfully." }));
      }
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const exportFile = async (kind) => {
    if (!activeDoc) return;
    const res = await apiClient.get(`/docstudio/word/${activeDoc.id}/export_${kind}/`, { responseType: "blob" });
    const url = window.URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${activeDoc.title || "document"}.${kind}`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const exec = (cmd, val = null) => {
    document.execCommand(cmd, false, val);
    if (editorRef.current && activeDoc) {
      setActiveDoc({ ...activeDoc, content_html: editorRef.current.innerHTML });
      setSaveState("Unsaved...");
    }
  };

  const deleteDoc = async (id) => {
    await apiClient.delete(`/docstudio/word/${id}/`);
    const rem = docs.filter((d) => d.id !== id);
    setDocs(rem);
    setActiveDoc(rem[0] || null);
  };

  return (
    <div className="row g-3">
      <div className="col-lg-4">
        <div className="sl-card d-flex flex-column gap-3">
          <div className="d-flex justify-content-between align-items-center">
            <h1 className="h5 mb-0 d-flex align-items-center gap-2"><FileText size={18} style={{ color: "var(--sl-teal)" }} /> Word Studio</h1>
            <button type="button" className="sl-btn-primary btn-sm" onClick={() => createFromTemplate(null)}><Plus size={14} /> Blank</button>
          </div>
          <label className="sl-btn-outline btn-sm text-center mb-0" style={{ cursor: "pointer" }}>
            <Upload size={14} /> Import .DOCX
            <input type="file" accept=".docx" hidden onChange={handleImportDocx} />
          </label>
          <div>
            <div className="small fw-semibold mb-1">Academic Templates</div>
            <div className="d-flex flex-wrap gap-1">
              {templates.map((t) => (
                <button key={t.id} type="button" className="sl-btn-outline btn-sm py-0 px-2" style={{ fontSize: "0.75rem" }} onClick={() => createFromTemplate(t)}>
                  {t.name}
                </button>
              ))}
            </div>
          </div>
          <div className="d-flex flex-column gap-2" style={{ maxHeight: 340, overflowY: "auto" }}>
            {docs.map((d) => (
              <button
                key={d.id}
                type="button"
                onClick={() => {
                  setActiveDoc(d);
                  setSaveState("Saved");
                }}
                className="btn btn-sm text-start p-2 border"
                style={{
                  backgroundColor: activeDoc?.id === d.id ? "var(--sl-teal-soft)" : "var(--sl-surface-muted)",
                  color: "var(--sl-text)",
                }}
              >
                <div className="fw-semibold text-truncate">{d.title}</div>
                <div className="text-muted" style={{ fontSize: "0.73rem" }}>v{d.version_number} • {d.page_size}</div>
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="col-lg-8">
        {!activeDoc ? (
          <div className="sl-card text-center py-5 text-muted">Create a blank document, choose a template, or import a .docx file.</div>
        ) : (
          <div className="sl-card d-flex flex-column gap-3">
            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
              <span className="small text-muted">{saveState}</span>
              <div className="d-flex gap-1">
                <button type="button" className="sl-btn-outline btn-sm py-1 px-2" onClick={() => exportFile("docx")}><Download size={14} /> DOCX</button>
                <button type="button" className="sl-btn-primary btn-sm py-1 px-2" onClick={() => exportFile("pdf")}><Download size={14} /> PDF</button>
                <button type="button" className="sl-btn-outline btn-sm py-1 px-2 text-danger" onClick={() => deleteDoc(activeDoc.id)}><Trash2 size={14} /></button>
              </div>
            </div>

            <div className="row g-2">
              <div className="col-md-6">
                <input className="form-control fw-semibold" value={activeDoc.title} onChange={(e) => { setActiveDoc({ ...activeDoc, title: e.target.value }); setSaveState("Unsaved..."); }} />
              </div>
              <div className="col-md-3">
                <input className="form-control form-control-sm" placeholder="Header text" value={activeDoc.header_text || ""} onChange={(e) => { setActiveDoc({ ...activeDoc, header_text: e.target.value }); setSaveState("Unsaved..."); }} />
              </div>
              <div className="col-md-3">
                <select className="form-select form-select-sm" value={activeDoc.page_size} onChange={(e) => { setActiveDoc({ ...activeDoc, page_size: e.target.value }); setSaveState("Unsaved..."); }}>
                  <option value="A4">A4 Page</option>
                  <option value="LETTER">Letter Page</option>
                </select>
              </div>
            </div>

            <div className="sl-card-muted py-1 px-2 d-flex flex-wrap gap-1">
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => exec("formatBlock", "H1")}>H1</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => exec("formatBlock", "H2")}>H2</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => exec("formatBlock", "P")}>P</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2 fw-bold" onClick={() => exec("bold")}>B</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2 fst-italic" onClick={() => exec("italic")}>I</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2 text-decoration-underline" onClick={() => exec("underline")}>U</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => exec("justifyLeft")}>Left</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => exec("justifyCenter")}>Center</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => exec("insertUnorderedList")}>Bullets</button>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => exec("insertOrderedList")}>Numbered</button>
            </div>

            <div
              ref={editorRef}
              contentEditable
              suppressContentEditableWarning
              className="form-control p-4"
              style={{ minHeight: 380, overflowY: "auto" }}
              onInput={(e) => {
                setActiveDoc({ ...activeDoc, content_html: e.currentTarget.innerHTML });
                setSaveState("Unsaved...");
              }}
            />
          </div>
        )}
      </div>
    </div>
  );
}
