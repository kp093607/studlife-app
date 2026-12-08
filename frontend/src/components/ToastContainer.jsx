import React from "react";
import { useDispatch, useSelector } from "react-redux";
import { X } from "lucide-react";
import { dismissToast } from "../store/uiSlice";

export default function ToastContainer() {
  const toasts = useSelector((state) => state.ui.toasts);
  const dispatch = useDispatch();

  if (!toasts.length) return null;

  return (
    <div
      style={{
        position: "fixed",
        bottom: 20,
        right: 20,
        zIndex: 1080,
        display: "flex",
        flexDirection: "column",
        gap: 10,
        maxWidth: 360,
      }}
    >
      {toasts.map((t) => (
        <div
          key={t.id}
          className="sl-card d-flex align-items-start justify-content-between gap-2 py-2 px-3"
          style={{
            borderLeft: `4px solid ${
              t.type === "error" ? "var(--sl-danger)" : t.type === "success" ? "var(--sl-success)" : "var(--sl-teal)"
            }`,
          }}
        >
          <div style={{ fontSize: "0.88rem" }}>{t.message}</div>
          <button
            type="button"
            className="btn btn-sm p-0 border-0 text-muted"
            aria-label="Dismiss notification"
            onClick={() => dispatch(dismissToast(t.id))}
          >
            <X size={15} />
          </button>
        </div>
      ))}
    </div>
  );
}
