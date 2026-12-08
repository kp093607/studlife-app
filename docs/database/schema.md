# STUDLIFE Database Schema Guide

## Primary Engine

- Production: PostgreSQL (`USE_SQLITE=False`, configured via `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`).
- Local development / isolated automated tests: SQLite (`USE_SQLITE=True`).

## Key Normalized Entities & Relationships

- **Accounts & Security**: `accounts.User` (UUID PK, unique email, role, institution FK), `accounts.UserSession`, `accounts.OneTimeToken`, `accounts.FeedbackSubmission`, `audit_logs.AuditEvent`.
- **Institutions & Academics**: `institutions.Institution` -> `Department` -> `Course` -> `Batch` / `Semester` -> `Subject`; `TeacherClassAssignment`; `Enrollment`; `AcademicCalendarEvent`.
- **Learning & Assessments**:
  - `library.ResourceCategory`, `StudyMaterial`, `MaterialBookmark`, `MaterialRating`, `UserCollection`, `RecentlyViewedMaterial`.
  - `notes.NoteFolder` -> `Note` -> `NoteVersion`.
  - `flashcards.FlashcardDeck` -> `Flashcard` -> `FlashcardReview`.
  - `quizzes.Quiz` -> `QuizQuestion` -> `QuestionOption`; `QuizAttempt` -> `QuizAnswer`; `SmartRevisionItem`.
  - `examinations.Examination` -> `ExamSection` -> `ExamQuestion` -> `ExamOption`; `ExamInvitation`; `ExamAttempt` (stores `immutable_snapshot` JSON) -> `ExamAnswer`.
- **Productivity & Workspace**:
  - `docstudio.WordDocument` -> `DocumentVersion`; `SpreadsheetWorkbook`; `PresentationDeck`.
  - `files.FileFolder` -> `VaultFile`.
  - `planner.TimetableSlot`, `StudyTask`, `StudySession`, `PomodoroState`.
  - `groups.StudyGroup` -> `GroupMembership`, `GroupMessage`, `GroupSharedMaterial`, `GroupTask`.
  - `projects.Project` -> `ProjectMember`, `ProjectMilestone`, `ProjectTask`, `ProjectComment`.
  - `career.ResumeProfile`, `InterviewQuestion`, `InterviewProgress`, `AptitudeQuestion`, `AptitudeAttempt`, `CodingChallenge`, `CodingPracticeSubmission`, `JobOpportunity`, `JobApplication`.
- **AI, Analytics & Governance**:
  - `ai_assistant.AIConversation` -> `AIMessage`.
  - `gamification.XPTransaction` (unique on `(user, action_type, source_key)`), `AchievementBadge`, `UserAchievement`, `StudentCertificate`.
  - `dashboard.DashboardPreference`, `notifications.Notification`, `moderation.ContentReport`.
