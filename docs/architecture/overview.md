# STUDLIFE Architecture Overview

## Monorepo Layout

- `frontend/`: React 18 (JavaScript ES6+ only, zero TypeScript), Webpack 5 (dev server + code-split production build), Redux Toolkit, React Router v6, Bootstrap 5, custom CSS design tokens (light/dark), Axios with JWT rotation, GSAP, Framer Motion, Chart.js, DOMPurify, Lucide React.
- `backend/`: Python 3.13 + Django 5.1 + Django REST Framework + SimpleJWT + drf-spectacular OpenAPI + PostgreSQL (with SQLite selectable for isolated local dev/test).
- `docs/`: Architecture, database, API, deployment, and testing guides.
- `scripts/`: Production Nginx, systemd Gunicorn, and PostgreSQL backup scripts.

## Backend Modular Applications (`backend/apps/`)

1. `common`: UUID timestamped base model, role/owner permissions, consistent exception handler, HTML sanitizer (`bleach`), background threadpool executor, health check, global search.
2. `accounts`: Custom email-auth `User`, brute-force lockout, password reset/email verification tokens, session tracking, data export, deletion requests, role-scoped admin user management.
3. `institutions`: Institutions, departments, courses, batches, semesters, subjects, enrollments, teacher assignments, academic calendar, institution-scoped overview.
4. `library`: Categorized academic resources, moderation queue, copyright attestation, bookmarks, ratings, collections, recently viewed.
5. `notes`: Smart Notes with subject folders, HTML sanitization, pin/archive, version snapshots, ReportLab PDF export.
6. `flashcards`: Decks, note-to-flashcard extraction, SM-2 spaced repetition scheduling.
7. `quizzes`: Multi-type quiz engine (`single_choice`, `multiple_select`, `true_false`, `fill_blank`, `matching`, `short_answer`), hidden answer keys during attempts, server-side grading, partial credit, negative marking, Smart Revision queue, leaderboard.
8. `examinations`: Formal examinations with schedules, sections, server-enforced expiry, immutable answer snapshots, objective auto-grading, manual descriptive teacher evaluation.
9. `docstudio`: Word Studio (DOCX import/export, PDF export, 7 templates), Excel Studio (safe recursive-descent formula engine without `eval()`, XLSX/CSV import/export), PPT Studio (6 templates, PPTX & PDF export), PDF Tools (merge, split/extract, rotate, metadata, images-to-PDF).
10. `files`: Private File Vault with magic-byte verification, zip-slip/zip-bomb protection, path traversal sanitization, authenticated streaming download/preview.
11. `planner`: Weekly timetable, tasks with priorities & idempotent timezone-aware reminders, study sessions, persisted Pomodoro timer state.
12. `groups`: Public/private study groups, invite codes, strict membership checks, discussions, shared materials, shared tasks.
13. `projects`: Team projects, milestones, tasks, comments, 10-section academic project report draft.
14. `career`: Resume Builder + PDF export, Interview Prep bank, Aptitude timed practice, Coding Challenges structured Q&A (no unsafe server code execution), Job & Internship Tracker.
15. `ai_assistant`: Provider-independent AI Study Assistant (runs offline with note/library excerpt grounding when no paid API key is set; optional OpenAI-compatible provider via env vars), Tamil/Tanglish/English, beginner/intermediate/advanced levels, inaccuracy reporting.
16. `analytics` & `gamification` & `dashboard`: Real DB-calculated Learning DNA, atomic duplicate-safe XP awards, achievement badges, certificate wallet, customizable dashboard widgets.
17. `moderation` & `audit_logs`: Content reports, moderation resolution, immutable security/admin audit events.
