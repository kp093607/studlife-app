import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import apiClient, { extractErrorMessage, getStoredTokens, setStoredTokens } from "../services/apiClient";

export const fetchProfile = createAsyncThunk("auth/fetchProfile", async (_, { rejectWithValue }) => {
  try {
    const res = await apiClient.get("/auth/profile/");
    return res.data;
  } catch (err) {
    return rejectWithValue(extractErrorMessage(err));
  }
});

export const loginUser = createAsyncThunk("auth/login", async (credentials, { rejectWithValue }) => {
  try {
    const res = await apiClient.post("/auth/login/", credentials);
    setStoredTokens(res.data.tokens);
    if (res.data.session_id) {
      localStorage.setItem("studlife_session_id", res.data.session_id);
    }
    return res.data.user;
  } catch (err) {
    return rejectWithValue(extractErrorMessage(err, "Invalid email or password."));
  }
});

export const registerUser = createAsyncThunk("auth/register", async (payload, { rejectWithValue }) => {
  try {
    const res = await apiClient.post("/auth/register/", payload);
    setStoredTokens(res.data.tokens);
    return res.data.user;
  } catch (err) {
    return rejectWithValue(extractErrorMessage(err, "Registration failed."));
  }
});

export const updateProfile = createAsyncThunk("auth/updateProfile", async (payload, { rejectWithValue }) => {
  try {
    const res = await apiClient.patch("/auth/profile/", payload);
    return res.data;
  } catch (err) {
    return rejectWithValue(extractErrorMessage(err, "Could not update profile."));
  }
});

export const logoutUser = createAsyncThunk("auth/logout", async () => {
  const tokens = getStoredTokens();
  const sessionId = localStorage.getItem("studlife_session_id");
  try {
    if (tokens?.refresh) {
      await apiClient.post("/auth/logout/", { refresh: tokens.refresh, session_id: sessionId });
    }
  } catch {
    // clear local session regardless
  } finally {
    setStoredTokens(null);
    localStorage.removeItem("studlife_session_id");
  }
});

const initialState = {
  user: null,
  isAuthenticated: Boolean(getStoredTokens()?.access),
  loading: false,
  initialized: !getStoredTokens()?.access,
  error: null,
};

const authSlice = createSlice({
  name: "auth",
  initialState,
  reducers: {
    clearAuthError(state) {
      state.error = null;
    },
    forceLogout(state) {
      state.user = null;
      state.isAuthenticated = false;
      state.initialized = true;
      setStoredTokens(null);
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchProfile.pending, (state) => {
        state.loading = true;
      })
      .addCase(fetchProfile.fulfilled, (state, action) => {
        state.user = action.payload;
        state.isAuthenticated = true;
        state.loading = false;
        state.initialized = true;
      })
      .addCase(fetchProfile.rejected, (state) => {
        state.user = null;
        state.isAuthenticated = false;
        state.loading = false;
        state.initialized = true;
        setStoredTokens(null);
      })
      .addCase(loginUser.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(loginUser.fulfilled, (state, action) => {
        state.user = action.payload;
        state.isAuthenticated = true;
        state.loading = false;
        state.initialized = true;
      })
      .addCase(loginUser.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      .addCase(registerUser.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(registerUser.fulfilled, (state, action) => {
        state.user = action.payload;
        state.isAuthenticated = true;
        state.loading = false;
        state.initialized = true;
      })
      .addCase(registerUser.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      .addCase(updateProfile.fulfilled, (state, action) => {
        state.user = action.payload;
      })
      .addCase(logoutUser.fulfilled, (state) => {
        state.user = null;
        state.isAuthenticated = false;
        state.initialized = true;
      });
  },
});

export const { clearAuthError, forceLogout } = authSlice.actions;
export default authSlice.reducer;
