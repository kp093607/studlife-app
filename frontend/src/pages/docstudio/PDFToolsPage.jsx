import React, { useState } from "react";
import { useDispatch } from "react-redux";
import { FileCheck2, Merge, RotateCw, Scissors, Wrench } from "lucide-react";
import apiClient, { extractErrorMessage } from "../../services/apiClient";
import { pushToast } from "../../store/uiSlice";

export default function PDFToolsPage() {
  const dispatch = useDispatch();
  const [files, setFiles] = useState([]);
  const [pagesSpec, setPagesSpec] = useState("1");
  const [rotateDeg, setRotateDeg] = useState(90);
  const [metadataResult, setMetadataResult] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [zoom, setZoom] = useState(100);

  const handleFileChange = (e) => {
    const selected = Array.from(e.target.files || []);
    setFiles(selected);
    setMetadataResult(null);
    if (selected[0] && selected[0].type === "application/pdf") {
      setPreviewUrl(URL.createObjectURL(selected[0]));
    } else {
      setPreviewUrl("");
    }
  };

  const runOperation = async (operation, outFilename) => {
    if (!files.length) {
      dispatch(pushToast({ type: "error", message: "Please select PDF or image file(s) first." }));
      return;
    }
    const fd = new FormData();
    fd.append("operation", operation);
    fd.append("pages", pagesSpec);
    fd.append("rotate", String(rotateDeg));
    files.forEach((f) => fd.append("files", f));

    try {
      if (operation === "metadata") {
        const res = await apiClient.post("/docstudio/pdf-tools/", fd, { headers: { "Content-Type": "multipart/form-data" } });
        setMetadataResult(res.data);
        return;
      }
      const res = await apiClient.post("/docstudio/pdf-tools/", fd, {
        headers: { "Content-Type": "multipart/form-data" },
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = outFilename;
      a.click();
      window.URL.revokeObjectURL(url);
      dispatch(pushToast({ type: "success", message: `Completed PDF ${operation}.` }));
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  return (
    <div className="d-flex flex-column gap-3">
      <div className="sl-card">
        <h1 className="h4 mb-1 d-flex align-items-center gap-2"><Wrench size={20} style={{ color: "var(--sl-teal)" }} /> PDF Tools</h1>
        <p className="text-muted small mb-3">View, inspect metadata, merge, split/extract pages, rotate, or convert images to PDF.</p>

        <input type="file" multiple accept=".pdf,image/*" className="form-control mb-3" onChange={handleFileChange} />

        <div className="row g-2 align-items-end">
          <div className="col-md-3">
            <label className="form-label small">Page Range (e.g. 1-3,5)</label>
            <input className="form-control form-control-sm" value={pagesSpec} onChange={(e) => setPagesSpec(e.target.value)} />
          </div>
          <div className="col-md-2">
            <label className="form-label small">Rotate</label>
            <select className="form-select form-select-sm" value={rotateDeg} onChange={(e) => setRotateDeg(Number(e.target.value))}>
              <option value={90}>90°</option>
              <option value={180}>180°</option>
              <option value={270}>270°</option>
            </select>
          </div>
          <div className="col-md-7 d-flex flex-wrap gap-2">
            <button type="button" className="sl-btn-outline btn-sm" onClick={() => runOperation("metadata", "")}><FileCheck2 size={14} /> Metadata</button>
            <button type="button" className="sl-btn-primary btn-sm" onClick={() => runOperation("merge", "merged.pdf")}><Merge size={14} /> Merge PDFs</button>
            <button type="button" className="sl-btn-outline btn-sm" onClick={() => runOperation("extract", "extracted.pdf")}><Scissors size={14} /> Extract Pages</button>
            <button type="button" className="sl-btn-outline btn-sm" onClick={() => runOperation("rotate", "rotated.pdf")}><RotateCw size={14} /> Rotate</button>
            <button type="button" className="sl-btn-outline btn-sm" onClick={() => runOperation("images_to_pdf", "images.pdf")}>Images to PDF</button>
          </div>
        </div>
      </div>

      {metadataResult && (
        <div className="sl-card-muted small">
          <strong>Page Count:</strong> {metadataResult.page_count}
          <pre className="mb-0 mt-2">{JSON.stringify(metadataResult.metadata, null, 2)}</pre>
        </div>
      )}

      {previewUrl && (
        <div className="sl-card">
          <div className="d-flex justify-content-between align-items-center mb-2">
            <strong className="small">PDF Viewer Preview</strong>
            <div className="d-flex gap-2 align-items-center">
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => setZoom((z) => Math.max(50, z - 15))}>-</button>
              <span className="small">{zoom}%</span>
              <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={() => setZoom((z) => Math.min(180, z + 15))}>+</button>
            </div>
          </div>
          <iframe title="PDF Preview" src={`${previewUrl}#zoom=${zoom}`} style={{ width: "100%", height: 520, border: "1px solid var(--sl-border)", borderRadius: 8 }} />
        </div>
      )}
    </div>
  );
}
