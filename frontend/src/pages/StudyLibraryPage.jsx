import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Bookmark, Download, Flag, Plus, Star, Upload } from "lucide-react";
import { useDebounce } from "../hooks/useDebounce";
import apiClient, { extractErrorMessage } from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

export default function StudyLibraryPage() {
  const dispatch = useDispatch();
  const [materials, setMaterials] = useState([]);
  const [categories, setCategories] = useState([]);
  const [search, setSearch] = useState("");
  const debounced = useDebounce(search, 300);
  const [subjectFilter, setSubjectFilter] = useState("");
  const [showUpload, setShowUpload] = useState(false);
  const [form, setForm] = useState({
    title: "", subject_name: "", department_name: "", semester_number: "",
    category: "", description: "", text_excerpt: "", is_copyright_attested: false, file: null,
  });

  const loadData = async () => {
    const [mRes, cRes] = await Promise.all([
      apiClient.get("/library/materials/", { params: { search: debounced || undefined, subject_name: subjectFilter || undefined } }),
      apiClient.get("/library/categories/"),
    ]);
    setMaterials(mRes.data.results || mRes.data || []);
    setCategories(cRes.data.results || cRes.data || []);
  };

  useEffect(() => {
    loadData();
  }, [debounced, subjectFilter]);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!form.is_copyright_attested) {
      dispatch(pushToast({ type: "error", message: "Please attest that you have rights to share this material." }));
      return;
    }
    const fd = new FormData();
    Object.entries(form).forEach(([k, v]) => {
      if (v !== null && v !== "") fd.append(k, v);
    });
    try {
      await apiClient.post("/library/materials/", fd, { headers: { "Content-Type": "multipart/form-data" } });
      dispatch(pushToast({ type: "success", message: "Material submitted to Study Library." }));
      setShowUpload(false);
      loadData();
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const toggleBookmark = async (id) => {
    await apiClient.post(`/library/materials/${id}/bookmark/`);
    loadData();
  };

  const rateMaterial = async (id, rating) => {
    await apiClient.post(`/library/materials/${id}/rate/`, { rating });
    dispatch(pushToast({ type: "success", message: `Rated ${rating}/5` }));
    loadData();
  };

  const reportMaterial = async (id) => {
    await apiClient.post("/moderation/reports/", {
      target_type: "library_material",
      target_id: id,
      reason: "Copyright or inaccurate content",
    });
    dispatch(pushToast({ type: "info", message: "Report submitted to moderators." }));
  };

  const downloadFile = async (m) => {
    try {
      const res = await apiClient.get(`/library/materials/${m.id}/download/`, { responseType: "blob" });
      const url = window.URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = m.file_name || `${m.title}.pdf`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch {
      dispatch(pushToast({ type: "info", message: "This entry has text/excerpt notes without a binary attachment." }));
    }
  };

  return (
    <div className="d-flex flex-column gap-3">
      <div className="sl-card d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div>
          <h1 className="h3 mb-0">Study Library</h1>
          <p className="text-muted small mb-0">Subject notes, previous papers, lab manuals, and reference materials.</p>
        </div>
        <button type="button" className="sl-btn-primary d-inline-flex align-items-center gap-1" onClick={() => setShowUpload((s) => !s)}>
          <Plus size={16} /> Contribute Material
        </button>
      </div>

      {showUpload && (
        <form onSubmit={handleUpload} className="sl-card row g-3">
          <div className="col-md-6">
            <label className="form-label small fw-semibold">Title *</label>
            <input className="form-control" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </div>
          <div className="col-md-3">
            <label className="form-label small fw-semibold">Subject</label>
            <input className="form-control" value={form.subject_name} onChange={(e) => setForm({ ...form, subject_name: e.target.value })} />
          </div>
          <div className="col-md-3">
            <label className="form-label small fw-semibold">Category</label>
            <select className="form-select" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              <option value="">General</option>
              {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-semibold">Description / Excerpt</label>
            <textarea className="form-control" rows={2} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-semibold">Attach Document (PDF/DOCX/PPTX/TXT)</label>
            <input type="file" className="form-control" onChange={(e) => setForm({ ...form, file: e.target.files[0] })} />
          </div>
          <div className="col-12 d-flex justify-content-between align-items-center">
            <label className="form-check-label small">
              <input type="checkbox" className="form-check-input me-2" checked={form.is_copyright_attested} onChange={(e) => setForm({ ...form, is_copyright_attested: e.target.checked })} />
              I confirm this resource is original or authorized for educational sharing (no copyrighted piracy).
            </label>
            <button type="submit" className="sl-btn-primary d-inline-flex align-items-center gap-1"><Upload size={15} /> Submit</button>
          </div>
        </form>
      )}

      <div className="sl-card d-flex flex-wrap gap-2">
        <input className="form-control flex-grow-1" style={{ maxWidth: 340 }} placeholder="Search materials..." value={search} onChange={(e) => setSearch(e.target.value)} />
        <input className="form-control" style={{ maxWidth: 220 }} placeholder="Filter by subject..." value={subjectFilter} onChange={(e) => setSubjectFilter(e.target.value)} />
      </div>

      <div className="row g-3">
        {materials.length === 0 ? (
          <div className="col-12"><div className="sl-card text-center text-muted py-5">No matching study materials found.</div></div>
        ) : (
          materials.map((m) => (
            <div className="col-md-6 col-xl-4" key={m.id}>
              <div className="sl-card h-100 d-flex flex-column justify-content-between gap-2">
                <div>
                  <div className="d-flex justify-content-between align-items-start gap-2 mb-1">
                    <span className="sl-badge-teal">{m.subject_name || m.category_name || "Resource"}</span>
                    <span className="sl-badge-gold text-uppercase">{m.file_type}</span>
                  </div>
                  <h2 className="h6 mt-2 mb-1">{m.title}</h2>
                  <p className="text-muted small mb-2">{m.description || m.text_excerpt?.slice(0, 120)}</p>
                </div>
                <div className="pt-2 border-top d-flex justify-content-between align-items-center">
                  <div className="small text-muted d-flex align-items-center gap-2">
                    <button type="button" className="btn btn-link btn-sm p-0 text-warning" onClick={() => rateMaterial(m.id, 5)} title="Rate 5 stars">
                      <Star size={14} /> {m.average_rating || 0}
                    </button>
                    <span>• {m.downloads_count} dl</span>
                  </div>
                  <div className="d-flex gap-1">
                    <button type="button" className="sl-btn-outline btn-sm py-1 px-2" onClick={() => toggleBookmark(m.id)} title="Bookmark">
                      <Bookmark size={14} fill={m.is_bookmarked ? "currentColor" : "none"} />
                    </button>
                    {m.file_name && (
                      <button type="button" className="sl-btn-outline btn-sm py-1 px-2" onClick={() => downloadFile(m)} title="Download">
                        <Download size={14} />
                      </button>
                    )}
                    <button type="button" className="sl-btn-outline btn-sm py-1 px-2" onClick={() => reportMaterial(m.id)} title="Report">
                      <Flag size={14} />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
