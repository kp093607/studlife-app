# STUDLIFE REST API Reference

All endpoints are versioned under `/api/v1/`. Interactive OpenAPI / Swagger UI is served at:
- `/api/schema/` (OpenAPI 3.0 JSON/YAML)
- `/api/docs/` (Swagger UI)

## Core Route Groups

- **Auth & Users**: `/api/v1/auth/` (`register/`, `login/`, `refresh/`, `logout/`, `profile/`, `forgot-password/`, `reset-password/`, `verify-email/`, `change-password/`, `sessions/`, `export-data/`, `delete-request/`, `users/`, `feedback/`)
- **Common**: `/api/v1/common/health/`, `/api/v1/common/search/?q=...`
- **Institutions**: `/api/v1/institutions/` (`institutions/`, `departments/`, `courses/`, `batches/`, `semesters/`, `subjects/`, `teacher-assignments/`, `enrollments/`, `calendar/`, `overview/`)
- **Dashboard**: `/api/v1/dashboard/overview/`, `/api/v1/dashboard/widgets/`
- **AI Assistant**: `/api/v1/ai/conversations/` (`ask/`, `report_message/`)
- **Study Library**: `/api/v1/library/` (`categories/`, `materials/`, `collections/`)
- **Smart Notes**: `/api/v1/notes/` (`folders/`, `items/`, `items/{id}/export_pdf/`, `items/{id}/versions/`)
- **Flashcards**: `/api/v1/flashcards/` (`decks/`, `cards/`, `cards/due/`, `cards/{id}/review/`)
- **Quizzes**: `/api/v1/quizzes/` (`quizzes/`, `quizzes/{id}/start/`, `attempts/{id}/save_answer/`, `attempts/{id}/submit/`, `attempts/{id}/results/`, `smart-revision/`)
- **Examinations**: `/api/v1/examinations/` (`exams/`, `exams/{id}/start/`, `attempts/{id}/submit/`, `attempts/{id}/scorecard/`, `attempts/{id}/grade_descriptive/`)
- **DOCSTUDIO**: `/api/v1/docstudio/` (`word/`, `excel/`, `ppt/`, `pdf-tools/`)
- **File Vault**: `/api/v1/files/` (`folders/`, `items/`, `items/{id}/download/`, `items/{id}/preview/`, `items/storage_stats/`)
- **Planner**: `/api/v1/planner/` (`timetable/`, `tasks/`, `sessions/`, `pomodoro/`)
- **Group Study**: `/api/v1/groups/` (`join_by_code/`, `{id}/messages/`, `{id}/materials/`, `{id}/tasks/`)
- **Project Lab**: `/api/v1/projects/` (`{id}/members/`, `{id}/milestones/`, `{id}/tasks/`, `{id}/comments/`)
- **Career Hub**: `/api/v1/career/` (`resumes/`, `interview/`, `aptitude/`, `coding/`, `opportunities/`, `applications/`)
- **Analytics & Gamification**: `/api/v1/analytics/learning-dna/`, `/api/v1/analytics/teacher/`, `/api/v1/gamification/summary/`, `/api/v1/gamification/certificates/`
- **Notifications, Moderation, Audit**: `/api/v1/notifications/`, `/api/v1/moderation/reports/`, `/api/v1/audit-logs/`
