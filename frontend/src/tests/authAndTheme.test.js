import React from "react";
import { Provider } from "react-redux";
import { MemoryRouter } from "react-router-dom";
import { configureStore } from "@reduxjs/toolkit";
import { fireEvent, render, screen } from "@testing-library/react";

import { translate } from "../locales/i18n";
import LoginPage from "../pages/auth/LoginPage";
import RegisterPage from "../pages/auth/RegisterPage";
import authReducer from "../store/authSlice";
import uiReducer, { setTheme, toggleTheme } from "../store/uiSlice";
import apiClient from "../services/apiClient";

jest.mock("../services/apiClient", () => ({
  __esModule: true,
  default: {
    get: jest.fn(() => Promise.resolve({ data: [] })),
    post: jest.fn(),
    patch: jest.fn(),
  },
  extractErrorMessage: (err, fb) => err?.response?.data?.detail || fb,
  getStoredTokens: () => null,
  setStoredTokens: jest.fn(),
}));

function makeTestStore(preloadedAuth = {}) {
  return configureStore({
    reducer: { auth: authReducer, ui: uiReducer },
    preloadedState: {
      auth: { user: null, isAuthenticated: false, loading: false, initialized: true, error: null, ...preloadedAuth },
    },
  });
}

describe("Authentication, Theme & i18n", () => {
  test("renders Login page and displays API error state", () => {
    const store = makeTestStore({ error: "Invalid email or password." });
    render(
      <Provider store={store}>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </Provider>
    );
    expect(screen.getByText(/Sign in to STUDLIFE/i)).toBeInTheDocument();
    expect(screen.getByText(/Invalid email or password/i)).toBeInTheDocument();
  });

  test("toggles theme and updates localStorage", () => {
    const store = makeTestStore();
    store.dispatch(setTheme("light"));
    expect(store.getState().ui.theme).toBe("light");
    store.dispatch(toggleTheme());
    expect(store.getState().ui.theme).toBe("dark");
    expect(localStorage.getItem("studlife_theme")).toBe("dark");
  });

  test("Register page validates password mismatch", async () => {
    apiClient.get.mockResolvedValueOnce({ data: [] });
    const store = makeTestStore();
    const { container } = render(
      <Provider store={store}>
        <MemoryRouter>
          <RegisterPage />
        </MemoryRouter>
      </Provider>
    );
    const inputs = container.querySelectorAll("input");
    fireEvent.change(inputs[0], { target: { value: "Student Name" } });
    fireEvent.change(inputs[1], { target: { value: "student@test.edu" } });
    fireEvent.change(inputs[7], { target: { value: "Password123!" } });
    fireEvent.change(inputs[8], { target: { value: "Different123!" } });
    fireEvent.submit(container.querySelector("form"));
    expect(await screen.findByText(/Passwords do not match/i)).toBeInTheDocument();
  });

  test("translates English and Tamil locale keys", () => {
    expect(translate("en", "nav.dashboard")).toBe("Dashboard");
    expect(translate("ta", "nav.dashboard")).toBe("முகப்பு");
  });
});
