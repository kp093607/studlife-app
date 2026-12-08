import React from "react";

export function PageSkeleton({ rows = 3 }) {
  return (
    <div className="d-flex flex-column gap-3" aria-busy="true" aria-label="Loading content">
      <div className="sl-skeleton" style={{ height: 42, width: "45%" }} />
      <div className="row g-3">
        {Array.from({ length: rows }).map((_, idx) => (
          <div className="col-12 col-md-4" key={idx}>
            <div className="sl-skeleton" style={{ height: 140 }} />
          </div>
        ))}
      </div>
      <div className="sl-skeleton" style={{ height: 220 }} />
    </div>
  );
}

export default PageSkeleton;
