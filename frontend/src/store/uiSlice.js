import { createSlice } from "@reduxjs/toolkit";

const savedTheme = localStorage.getItem("studlife_theme") || "light";
const savedLang = localStorage.getItem("studlife_lang") || "en";
const savedReduced = localStorage.getItem("studlife_reduced_motion") === "true";
const savedContrast = localStorage.getItem("studlife_high_contrast") === "true";

const uiSlice = createSlice({
  name: "ui",
  initialState: {
    theme: savedTheme,
    language: savedLang,
    sidebarCollapsed: false,
    mobileDrawerOpen: false,
    reducedMotion: savedReduced,
    highContrast: savedContrast,
    toasts: [],
  },
  reducers: {
    setTheme(state, action) {
      state.theme = action.payload === "dark" ? "dark" : "light";
      localStorage.setItem("studlife_theme", state.theme);
    },
    toggleTheme(state) {
      state.theme = state.theme === "dark" ? "light" : "dark";
      localStorage.setItem("studlife_theme", state.theme);
    },
    setLanguage(state, action) {
      state.language = action.payload === "ta" ? "ta" : "en";
      localStorage.setItem("studlife_lang", state.language);
    },
    toggleSidebar(state) {
      state.sidebarCollapsed = !state.sidebarCollapsed;
    },
    setMobileDrawerOpen(state, action) {
      state.mobileDrawerOpen = Boolean(action.payload);
    },
    setReducedMotion(state, action) {
      state.reducedMotion = Boolean(action.payload);
      localStorage.setItem("studlife_reduced_motion", String(state.reducedMotion));
    },
    setHighContrast(state, action) {
      state.highContrast = Boolean(action.payload);
      localStorage.setItem("studlife_high_contrast", String(state.highContrast));
    },
    pushToast(state, action) {
      const id = Date.now() + Math.random();
      state.toasts.push({ id, type: "info", ...action.payload });
    },
    dismissToast(state, action) {
      state.toasts = state.toasts.filter((t) => t.id !== action.payload);
    },
  },
});

export const {
  setTheme, toggleTheme, setLanguage, toggleSidebar,
  setMobileDrawerOpen, setReducedMotion, setHighContrast,
  pushToast, dismissToast,
} = uiSlice.actions;

export default uiSlice.reducer;
