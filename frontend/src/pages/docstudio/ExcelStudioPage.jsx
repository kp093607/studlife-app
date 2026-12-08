import React, { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Bar } from "react-chartjs-2";
import { Chart as ChartJS, BarElement, CategoryScale, LinearScale, Tooltip, Legend } from "chart.js";
import { Download, FileSpreadsheet, Plus, RotateCcw, Save, Upload } from "lucide-react";
import apiClient, { extractErrorMessage } from "../../services/apiClient";
import { pushToast } from "../../store/uiSlice";

ChartJS.register(BarElement, CategoryScale, LinearScale, Tooltip, Legend);

const COLS = ["A", "B", "C", "D", "E", "F", "G", "H"];
const ROWS = 12;

export default function ExcelStudioPage() {
  const dispatch = useDispatch();
  const [workbooks, setWorkbooks] = useState([]);
  const [activeWb, setActiveWb] = useState(null);
  const [sheetIdx, setSheetIdx] = useState(0);
  const [selectedCell, setSelectedCell] = useState("A1");
  const [evaluated, setEvaluated] = useState({});
  const [undoStack, setUndoStack] = useState([]);
  const [showChart, setShowChart] = useState(false);

  const loadWorkbooks = async () => {
    const res = await apiClient.get("/docstudio/excel/");
    const list = res.data.results || res.data || [];
    setWorkbooks(list);
    if (list.length && !activeWb) {
      setActiveWb(list[0]);
      setEvaluated(list[0].evaluated_sheets?.[0]?.values || {});
    }
  };

  useEffect(() => {
    loadWorkbooks();
  }, []);

  const currentSheet = activeWb?.sheets?.[sheetIdx] || { name: "Sheet1", cells: {} };

  const evaluateCells = async (cells) => {
    try {
      const res = await apiClient.post("/docstudio/excel/evaluate/", { cells });
      setEvaluated(res.data.values || {});
    } catch {
      // keep previous evaluated values
    }
  };

  const createWorkbook = async () => {
    const res = await apiClient.post("/docstudio/excel/", {
      title: `Workbook ${workbooks.length + 1}`,
      sheets: [{ name: "Sheet1", cells: { A1: { raw: "Item" }, B1: { raw: "Score" }, A2: { raw: "Math" }, B2: { raw: "88" }, A3: { raw: "CS" }, B3: { raw: "94" }, A4: { raw: "Avg" }, B4: { raw: "=AVERAGE(B2:B3)" } } }],
    });
    setWorkbooks([res.data, ...workbooks]);
    setActiveWb(res.data);
    setSheetIdx(0);
    setEvaluated(res.data.evaluated_sheets?.[0]?.values || {});
  };

  const updateCellRaw = (ref, rawVal) => {
    if (!activeWb) return;
    setUndoStack((prev) => [...prev.slice(-19), JSON.stringify(activeWb.sheets)]);
    const nextSheets = activeWb.sheets.map((s, idx) =>
      idx === sheetIdx ? { ...s, cells: { ...(s.cells || {}), [ref]: { raw: rawVal } } } : s
    );
    setActiveWb({ ...activeWb, sheets: nextSheets });
    evaluateCells(nextSheets[sheetIdx].cells);
  };

  const handleUndo = () => {
    if (!undoStack.length || !activeWb) return;
    const prevSheets = JSON.parse(undoStack[undoStack.length - 1]);
    setUndoStack((s) => s.slice(0, -1));
    setActiveWb({ ...activeWb, sheets: prevSheets });
    evaluateCells(prevSheets[sheetIdx]?.cells || {});
  };

  const saveWorkbook = async () => {
    if (!activeWb) return;
    const res = await apiClient.patch(`/docstudio/excel/${activeWb.id}/`, {
      title: activeWb.title,
      sheets: activeWb.sheets,
      active_sheet_index: sheetIdx,
    });
    setActiveWb(res.data);
    setEvaluated(res.data.evaluated_sheets?.[sheetIdx]?.values || {});
    dispatch(pushToast({ type: "success", message: "Workbook saved & formulas verified." }));
  };

  const addSheet = () => {
    if (!activeWb) return;
    const next = [...activeWb.sheets, { name: `Sheet${activeWb.sheets.length + 1}`, cells: {} }];
    setActiveWb({ ...activeWb, sheets: next });
    setSheetIdx(next.length - 1);
    setEvaluated({});
  };

  const handleImport = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await apiClient.post("/docstudio/excel/import_file/", fd, { headers: { "Content-Type": "multipart/form-data" } });
      setWorkbooks([res.data, ...workbooks]);
      setActiveWb(res.data);
      setSheetIdx(0);
      setEvaluated(res.data.evaluated_sheets?.[0]?.values || {});
    } catch (err) {
      dispatch(pushToast({ type: "error", message: extractErrorMessage(err) }));
    }
  };

  const exportFile = async (kind) => {
    if (!activeWb) return;
    await saveWorkbook();
    const res = await apiClient.get(`/docstudio/excel/${activeWb.id}/export_${kind}/`, {
      params: { sheet_index: sheetIdx },
      responseType: "blob",
    });
    const url = window.URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${activeWb.title || "workbook"}.${kind}`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  // Build simple chart from Col A labels & Col B numeric values
  const chartLabels = [];
  const chartValues = [];
  for (let r = 1; r <= ROWS; r += 1) {
    const lbl = evaluated[`A${r}`] ?? currentSheet.cells?.[`A${r}`]?.raw;
    const val = Number(evaluated[`B${r}`] ?? currentSheet.cells?.[`B${r}`]?.raw);
    if (lbl && !Number.isNaN(val)) {
      chartLabels.push(String(lbl));
      chartValues.push(val);
    }
  }

  return (
    <div className="d-flex flex-column gap-3">
      <div className="sl-card d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div>
          <h1 className="h4 mb-0 d-flex align-items-center gap-2"><FileSpreadsheet size={20} style={{ color: "var(--sl-teal)" }} /> Excel Studio</h1>
          <div className="small text-muted">Safe server-evaluated formulas: SUM, AVERAGE, COUNT, MIN, MAX, arithmetic, cell/range refs.</div>
        </div>
        <div className="d-flex flex-wrap gap-2">
          <button type="button" className="sl-btn-primary btn-sm" onClick={createWorkbook}><Plus size={14} /> New Workbook</button>
          <label className="sl-btn-outline btn-sm mb-0" style={{ cursor: "pointer" }}>
            <Upload size={14} /> Import XLSX/CSV
            <input type="file" accept=".xlsx,.csv" hidden onChange={handleImport} />
          </label>
          {activeWb && (
            <>
              <button type="button" className="sl-btn-outline btn-sm" onClick={handleUndo}><RotateCcw size={14} /> Undo</button>
              <button type="button" className="sl-btn-primary btn-sm" onClick={saveWorkbook}><Save size={14} /> Save</button>
              <button type="button" className="sl-btn-outline btn-sm" onClick={() => exportFile("xlsx")}><Download size={14} /> XLSX</button>
              <button type="button" className="sl-btn-outline btn-sm" onClick={() => exportFile("csv")}><Download size={14} /> CSV</button>
              <button type="button" className="sl-btn-outline btn-sm" onClick={() => setShowChart((c) => !c)}>Chart</button>
            </>
          )}
        </div>
      </div>

      {workbooks.length > 0 && (
        <div className="d-flex flex-wrap gap-2">
          {workbooks.map((wb) => (
            <button
              key={wb.id}
              type="button"
              className={activeWb?.id === wb.id ? "sl-btn-primary btn-sm" : "sl-btn-outline btn-sm"}
              onClick={() => {
                setActiveWb(wb);
                setSheetIdx(0);
                setEvaluated(wb.evaluated_sheets?.[0]?.values || {});
              }}
            >
              {wb.title}
            </button>
          ))}
        </div>
      )}

      {activeWb && (
        <div className="sl-card d-flex flex-column gap-3">
          <div className="row g-2 align-items-center">
            <div className="col-md-4">
              <input className="form-control form-control-sm fw-semibold" value={activeWb.title} onChange={(e) => setActiveWb({ ...activeWb, title: e.target.value })} />
            </div>
            <div className="col-md-8 d-flex align-items-center gap-2">
              <span className="sl-badge-teal">{selectedCell}</span>
              <input
                className="form-control form-control-sm font-monospace"
                placeholder="Formula or value (e.g. =SUM(B2:B4))"
                value={currentSheet.cells?.[selectedCell]?.raw || ""}
                onChange={(e) => updateCellRaw(selectedCell, e.target.value)}
              />
            </div>
          </div>

          <div className="table-responsive">
            <table className="table table-bordered table-sm mb-0">
              <thead>
                <tr>
                  <th style={{ width: 42 }}>#</th>
                  {COLS.map((c) => <th key={c} className="text-center">{c}</th>)}
                </tr>
              </thead>
              <tbody>
                {Array.from({ length: ROWS }).map((_, rIdx) => {
                  const rowNum = rIdx + 1;
                  return (
                    <tr key={rowNum}>
                      <th className="text-center small text-muted">{rowNum}</th>
                      {COLS.map((col) => {
                        const ref = `${col}${rowNum}`;
                        const raw = currentSheet.cells?.[ref]?.raw || "";
                        const display = selectedCell === ref ? raw : (evaluated[ref] ?? raw);
                        return (
                          <td key={ref} className="p-0" style={{ minWidth: 96 }}>
                            <input
                              className="form-control form-control-sm border-0 rounded-0"
                              value={display}
                              onFocus={() => setSelectedCell(ref)}
                              onChange={(e) => updateCellRaw(ref, e.target.value)}
                            />
                          </td>
                        );
                      })}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div className="d-flex flex-wrap gap-2 align-items-center">
            {activeWb.sheets.map((s, idx) => (
              <button
                key={idx}
                type="button"
                className={idx === sheetIdx ? "sl-btn-primary btn-sm py-0 px-2" : "sl-btn-outline btn-sm py-0 px-2"}
                onClick={() => {
                  setSheetIdx(idx);
                  evaluateCells(s.cells || {});
                }}
              >
                {s.name}
              </button>
            ))}
            <button type="button" className="sl-btn-outline btn-sm py-0 px-2" onClick={addSheet}>+ Sheet</button>
          </div>

          {showChart && chartLabels.length > 0 && (
            <div className="sl-card-muted" style={{ maxHeight: 280 }}>
              <Bar
                data={{
                  labels: chartLabels,
                  datasets: [{ label: "Column B Values", data: chartValues, backgroundColor: "#1B7A78" }],
                }}
                options={{ maintainAspectRatio: false }}
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
