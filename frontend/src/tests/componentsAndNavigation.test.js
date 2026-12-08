import React from "react";
import { Provider } from "react-redux";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";

import ProtectedRoute from "../components/ProtectedRoute";
import DashboardPage from "../pages/DashboardPage";
import apiClient from "../services/apiClient";
import authReducer from "../store/authSlice";
import uiReducer from "../store/uiSlice";

jest.mock("../services/apiClient", () => ({
  __esModule: true,
  default: {
    get: jest.fn(),
    post: jest.fn(),
    patch: jest.fn(),
  },
  extractErrorMessage: (err, fb) => fb || "Error",
  getStoredTokens: () => null,
  setStoredTokens: jest.fn(),
}));

function makeStore(authOverrides = {}) {
  return configureStore({
    reducer: { auth: authReducer, ui: uiReducer },
    preloadedState: {
      auth: {
        user: null,
        isAuthenticated: false,
        loading: false,
        initialized: true,
        error: null,
        ...authOverrides,
      },
    },
  });
}

describe("Protected Routes & Dashboard Integration", () => {
  test("ProtectedRoute redirects unauthenticated users to login", () => {
    const store = makeStore({ isAuthenticated: false, user: null });
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={["/dashboard"]}>
          <Routes>
            <Route path="/login" element={<div>Login Gate</div>} />
            <Route path="/dashboard" element={<ProtectedRoute><div>Secret Dashboard</div></ProtectedRoute>} />
          </Routes>
        </MemoryRouter>
      </Provider>
    );
    expect(screen.getByText("Login Gate")).toBeInTheDocument();
    expect(screen.queryByText("Secret Dashboard")).not.toBeInTheDocument();
  });

  test("ProtectedRoute blocks student from super_admin route", () => {
    const store = makeStore({
      isAuthenticated: true,
      user: { id: "1", full_name: "Stud", role: "student" },
    });
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={["/admin"]}>
          <Routes>
            <Route path="/dashboard" element={<div>Student Home</div>} />
            <Route path="/admin" element={<ProtectedRoute allowedRoles={["super_admin"]}><div>Admin Only</div></ProtectedRoute>} />
          </Routes>
        </MemoryRouter>
      </Provider>
    );
    expect(screen.getByText("Student Home")).toBeInTheDocument();
    expect(screen.queryByText("Admin Only")).not.toBeInTheDocument();
  });

  test("DashboardPage renders real database metrics from API", async () => {
    apiClient.get.mockResolvedValueOnce({
      data: {
        user: { full_name: "Ananya Krishnan", institution_name: "Crescent Tech", department_name: "CSE", course_name: "B.Tech", semester_number: 5 },
        daily_goal: { target_minutes: 120, completed_minutes: 60, progress_percent: 50 },
        metrics: { study_streak_days: 4, total_learning_minutes: 320, quizzes_completed: 3, notes_count: 5, due_flashcards: 2, xp: { level: 2, total_xp: 210 } },
        today_schedule: [],
        upcoming_deadlines: [],
        upcoming_exams: [],
        recent_notes: [],
        recent_documents: [],
        recent_quiz_results: [],
        weak_topics: [],
        recommended_activities: [{ title: "Review 2 due flashcard(s)", description: "Recall", route: "/flashcards", action_label: "Start Review" }],
        widgets: [],
      },
    });
    const store = makeStore({ isAuthenticated: true, user: { full_name: "Ananya Krishnan", role: "student" } });
    render(
      <Provider store={store}>
        <MemoryRouter>
          <DashboardPage />
        </MemoryRouter>
      </Provider>
    );
    expect(await screen.findByText(/Welcome back, Ananya Krishnan/i)).toBeInTheDocument();
    expect(screen.getByText(/4 day\(s\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Level 2 \(210 XP\)/i)).toBeInTheDocument();
  });
});
