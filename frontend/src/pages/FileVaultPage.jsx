import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Download, Eye, FolderLock, FolderPlus, Star, Trash2, Upload } from "lucide-react";
import apiClient, { extractErrorMessage } from "../services/apiClient";
import { pushToast } from "../store/uiSlice";

export default function FileVaultPage() {
  const dispatch = useDispatch();
  const [files, setFiles] = useState([]);
  const [folders, setFolders] = useState([]);
  const [stats, setStats] = useState({ file_count: 0, used_bytes: 0, quota_bytes: 1 });
  const [selectedFolder, setSelectedFolder] = useState("");
  const [newFolder, setNewFolder] = useState("");
  const [previewInfo, setPreviewInfo] = useState(null);

  const loadAll = async () => {
    const [fRes, fldRes, stRes] = await Promise.all([
      apiClient.get("/files/items/", { params: selectedFolder ? { folder: selectedFolder } : {} }),
      apiClient.get("/files/folders/"),
      apiClient.get("/files/items/storage_stats/"),
    ]);
    setFiles(fRes.data.results || fRes.data || []);
    setFolders(fldRes.data.results || fldRes.data || []);
    setStats(stRes.data);
  };

  useEffect(() => {
    loadAll();
  }, [selectedFolder]);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    if (selectedFolder) fd.append("folder", selectedFolder);
    try {
      await apiClient.post("/files/items/", fd, { headers: { "Content-Type": "multipart/form-data" } });
      dispatch(pushToast({ type: "success", message: `${file.name} securely stored in File Vault.` }));
      loadAll();
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const createFolder = async (e) => {
    e.preventDefault();
    if (!newFolder.trim()) return;
    await apiClient.post("/files/folders/", { name: newFolder.trim() });
    setNewFolder("");
    loadAll();
  };

  const downloadFile = async (f) => {
    const res = await apiClient.get(`/files/items/${f.id}/download/`, { responseType: "blob" });
    const url = window.URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = f.original_name;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const previewFile = async (f) => {
    if (f.file_type === "txt" || f.file_type === "csv") {
      const res = await apiClient.get(`/files/items/${f.id}/preview/`);
      setPreviewInfo({ name: f.original_name, kind: "text", content: res.data.content });
    } else if (f.file_type === "image" || f.file_type === "pdf") {
      const res = await apiClient.get(`/files/items/${f.id}/preview/`, { responseType: "blob" });
      setPreviewInfo({ name: f.original_name, kind: f.file_type, url: URL.createObjectURL(res.data) });
    } else {
      dispatch(pushToast({ type: "info", message: "Inline preview supports PDF, images, TXT, and CSV. Use Download for Office/ZIP files." }));
    }
  };

  const usedMb = (stats.used_bytes / (1024 * 1024)).toFixed(2);
  const quotaMb = (stats.quota_bytes / (1024 * 1024)).toFixed(0);

  return (
    <div className="d-flex flex-column gap-3">
      <div className="sl-card d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div>
          <h1 className="h3 mb-0 d-flex align-items-center gap-2"><FolderLock size={20} style={{ color: "var(--sl-teal)" }} /> File Vault</h1>
          <div className="small text-muted">Private encrypted-transport file storage • Used {usedMb} MB / {quotaMb} MB ({stats.file_count} files)</div>
        </div>
        <label className="sl-btn-primary btn-sm mb-0" style={{ cursor: "pointer" }}>
          <Upload size={14} /> Upload File
          <input type="file" hidden onChange={handleUpload} />
        </label>
      </div>

      <div className="row g-3">
        <div className="col-md-3">
          <div className="sl-card d-flex flex-column gap-2">
            <form onSubmit={createFolder} className="d-flex gap-1">
              <input className="form-control form-control-sm" placeholder="New folder..." value={newFolder} onChange={(e) => setNewFolder(e.target.value)} />
              <button type="submit" className="sl-btn-outline btn-sm"><FolderPlus size={14} /></button>
            </form>
            <button type="button" className={`btn btn-sm text-start ${selectedFolder === "" ? "sl-btn-primary" : "sl-btn-outline"}`} onClick={() => setSelectedFolder("")}>All Files</button>
            {folders.map((fld) => (
              <button key={fld.id} type="button" className={`btn btn-sm text-start ${selectedFolder === fld.id ? "sl-btn-primary" : "sl-btn-outline"}`} onClick={() => setSelectedFolder(fld.id)}>
                {fld.name}
              </button>
            ))}
          </div>
        </div>

        <div className="col-md-9">
          <div className="sl-card">
            {files.length === 0 ? (
              <p className="text-muted text-center py-4 mb-0">No files in this folder yet. Upload PDF, DOCX, XLSX, PPTX, CSV, TXT, images, or ZIP.</p>
            ) : (
              <div className="table-responsive">
                <table className="table table-sm align-middle">
                  <thead><tr><th>Name</th><th>Type</th><th>Size</th><th>Actions</th></tr></thead>
                  <tbody>
                    {files.map((f) => (
                      <tr key={f.id}>
                        <td className="fw-semibold">{f.original_name}</td>
                        <td><span className="sl-badge-teal text-uppercase">{f.file_type}</span></td>
                        <td className="small text-muted">{(f.size_bytes / 1024).toFixed(1)} KB</td>
                        <td>
                          <div className="d-flex gap-1">
                            <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={async () => { await apiClient.patch(`/files/items/${f.id}/`, { is_favorite: !f.is_favorite }); loadAll(); }}>
                              <Star size={13} fill={f.is_favorite ? "currentColor" : "none"} />
                            </button>
                            <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => previewFile(f)}><Eye size={13} /></button>
                            <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => downloadFile(f)}><Download size={13} /></button>
                            <button type="button" className="sl-btn-outline btn-sm py-0 px-2 text-danger" onClick={async () => { await apiClient.delete(`/files/items/${f.id}/`); loadAll(); }}><Trash2 size={13} /></button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {previewInfo && (
            <div className="sl-card mt-3">
              <div className="d-flex justify-content-between align-items-center mb-2">
                <strong className="small">Preview: {previewInfo.name}</strong>
                <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => setPreviewInfo(null)}>Close</button>
              </div>
              {previewInfo.kind === "text" && <pre className="small mb-0" style={{ maxHeight: 300, overflowY: "auto" }}>{previewInfo.content}</pre>}
              {previewInfo.kind === "image" && <img src={previewInfo.url} alt={previewInfo.name} className="img-fluid rounded" style={{ maxHeight: 400 }} />}
              {previewInfo.kind === "pdf" && <iframe title={previewInfo.name} src={previewInfo.url} style={{ width: "100%", height: 420, border: 0 }} />}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
