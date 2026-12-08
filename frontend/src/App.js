import React, { Suspense, lazy, useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import ErrorBoundary from "./components/ErrorBoundary";
import PageSkeleton from "./components/PageSkeleton";
import ProtectedRoute from "./components/ProtectedRoute";
import ToastContainer from "./components/ToastContainer";
import AppShell from "./layouts/AppShell";
import { fetchProfile, forceLogout } from "./store/authSlice";

const LoginPage = lazy(() => import("./pages/auth/LoginPage"));
const RegisterPage = lazy(() => import("./pages/auth/RegisterPage"));
const ForgotPasswordPage = lazy(() => import("./pages/auth/ForgotPasswordPage"));
const ResetPasswordPage = lazy(() => import("./pages/auth/ResetPasswordPage"));
const ProfileSetupPage = lazy(() => import("./pages/auth/ProfileSetupPage"));

const DashboardPage = lazy(() => import("./pages/DashboardPage"));
const AIAssistantPage = lazy(() => import("./pages/AIAssistantPage"));
const StudyLibraryPage = lazy(() => import("./pages/StudyLibraryPage"));
const SmartNotesPage = lazy(() => import("./pages/SmartNotesPage"));
const FlashcardsPage = lazy(() => import("./pages/FlashcardsPage"));
const QuizArenaPage = lazy(() => import("./pages/QuizArenaPage"));
const ExamCenterPage = lazy(() => import("./pages/ExamCenterPage"));
const WordStudioPage = lazy(() => import("./pages/docstudio/WordStudioPage"));
const ExcelStudioPage = lazy(() => import("./pages/docstudio/ExcelStudioPage"));
const PPTStudioPage = lazy(() => import("./pages/docstudio/PPTStudioPage"));
const PDFToolsPage = lazy(() => import("./pages/docstudio/PDFToolsPage"));
const StudyPlannerPage = lazy(() => import("./pages/StudyPlannerPage"));
const GroupStudyPage = lazy(() => import("./pages/GroupStudyPage"));
const ProjectLabPage = lazy(() => import("./pages/ProjectLabPage"));
const CareerHubPage = lazy(() => import("./pages/CareerHubPage"));
const FileVaultPage = lazy(() => import("./pages/FileVaultPage"));
const AnalyticsPage = lazy(() => import("./pages/AnalyticsPage"));
const TeacherPortalPage = lazy(() => import("./pages/TeacherPortalPage"));
const InstitutionPortalPage = lazy(() => import("./pages/InstitutionPortalPage"));
const SuperAdminPage = lazy(() => import("./pages/SuperAdminPage"));
const SettingsPage = lazy(() => import("./pages/SettingsPage"));

function Shelled({ children, allowedRoles = null }) {
  return (
    <ProtectedRoute allowedRoles={allowedRoles}>
      <AppShell>{children}</AppShell>
    </ProtectedRoute>
  );
}

export default function App() {
  const dispatch = useDispatch();
  const { isAuthenticated, user } = useSelector((state) => state.auth);
  const { theme, reducedMotion, highContrast } = useSelector((state) => state.ui);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    document.documentElement.setAttribute("data-reduced-motion", String(reducedMotion));
    document.documentElement.setAttribute("data-high-contrast", String(highContrast));
  }, [theme, reducedMotion, highContrast]);

  useEffect(() => {
    if (isAuthenticated && !user) {
      dispatch(fetchProfile());
    }
    const onExpired = () => dispatch(forceLogout());
    window.addEventListener("studlife:session-expired", onExpired);
    return () => window.removeEventListener("studlife:session-expired", onExpired);
  }, [isAuthenticated, user, dispatch]);

  return (
    <ErrorBoundary>
      <BrowserRouter>
        <Suspense
          fallback={
            <div className="container py-5">
              <PageSkeleton rows={3} />
            </div>
          }
        >
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />
            <Route path="/profile-setup" element={<Shelled><ProfileSetupPage /></Shelled>} />

            <Route path="/dashboard" element={<Shelled><DashboardPage /></Shelled>} />
            <Route path="/ai-assistant" element={<Shelled><AIAssistantPage /></Shelled>} />
            <Route path="/library" element={<Shelled><StudyLibraryPage /></Shelled>} />
            <Route path="/notes" element={<Shelled><SmartNotesPage /></Shelled>} />
            <Route path="/flashcards" element={<Shelled><FlashcardsPage /></Shelled>} />
            <Route path="/quizzes" element={<Shelled><QuizArenaPage /></Shelled>} />
            <Route path="/quizzes/:id" element={<Shelled><QuizArenaPage /></Shelled>} />
            <Route path="/exams" element={<Shelled><ExamCenterPage /></Shelled>} />

            <Route path="/docstudio/word" element={<Shelled><WordStudioPage /></Shelled>} />
            <Route path="/docstudio/excel" element={<Shelled><ExcelStudioPage /></Shelled>} />
            <Route path="/docstudio/ppt" element={<Shelled><PPTStudioPage /></Shelled>} />
            <Route path="/docstudio/pdf" element={<Shelled><PDFToolsPage /></Shelled>} />

            <Route path="/planner" element={<Shelled><StudyPlannerPage /></Shelled>} />
            <Route path="/groups" element={<Shelled><GroupStudyPage /></Shelled>} />
            <Route path="/projects" element={<Shelled><ProjectLabPage /></Shelled>} />
            <Route path="/career" element={<Shelled><CareerHubPage /></Shelled>} />
            <Route path="/vault" element={<Shelled><FileVaultPage /></Shelled>} />
            <Route path="/analytics" element={<Shelled><AnalyticsPage /></Shelled>} />

            <Route path="/teacher" element={<Shelled allowedRoles={["teacher", "institution_admin", "super_admin"]}><TeacherPortalPage /></Shelled>} />
            <Route path="/institution" element={<Shelled allowedRoles={["institution_admin", "super_admin"]}><InstitutionPortalPage /></Shelled>} />
            <Route path="/admin" element={<Shelled allowedRoles={["super_admin"]}><SuperAdminPage /></Shelled>} />
            <Route path="/settings" element={<Shelled><SettingsPage /></Shelled>} />

            <Route path="/" element={<Navigate to={isAuthenticated ? "/dashboard" : "/login"} replace />} />
            <Route path="*" element={<Navigate to={isAuthenticated ? "/dashboard" : "/login"} replace />} />
          </Routes>
        </Suspense>
        <ToastContainer />
      </BrowserRouter>
    </ErrorBoundary>
  );
}
