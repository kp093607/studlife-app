# STUDLIFE Testing & Known Limitations

## Running Automated Tests

### Backend (pytest + pytest-django)
```bash
backend\.venv\Scripts\pytest backend/tests/
```

### Frontend (Jest + React Testing Library)
```bash
cd frontend
npm test -- --watchAll=false
```

### Webpack Production Build
```bash
cd frontend
npm run build
```

## Known Limitations (Honest Scope)

1. **PDF-to-DOCX / Complex DOCX Imports**: Word Studio imports standard paragraphs, headings, lists, and simple tables from `.docx`, and warns users when embedded shapes/charts are omitted. Complex PDF-to-DOCX layout conversion is intentionally not claimed.
2. **Coding Practice Execution**: Coding challenges provide problem statements, constraints, sample test cases, solution submission history, and reference approaches without executing arbitrary untrusted user code on the main web server.
3. **AI Study Assistant without External API**: When `AI_PROVIDER=none` (default), responses use grounded searches over the user's Smart Notes and approved Study Library materials with explicit offline-assistant labeling rather than generative LLM weights.
4. **Proctoring**: Examinations enforce server-side timers, attempt limits, and immutable answer snapshots; webcam/screen proctoring is intentionally not claimed.
5. **Malware Scanning**: File Vault enforces size limits, magic-byte validation, zip-slip/zip-bomb checks, and sanitized filenames; ClamAV integration is exposed as a boundary hook (`scan_file_for_malware`) for VM deployment.
