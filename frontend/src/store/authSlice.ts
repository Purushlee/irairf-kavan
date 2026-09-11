import { createSlice } from '@reduxjs/toolkit';
import type { PayloadAction } from '@reduxjs/toolkit';
import type { AuthState, User, Role } from '../types/auth';

const STORAGE_KEY = 'kavan_auth';

function loadPersistedState(): AuthState {
  const empty: AuthState = {
    user: null,
    accessToken: null,
    refreshToken: null,
    isAuthenticated: false,
    isLoading: true, // true until the app finishes hydrating on mount
  };

  if (typeof window === 'undefined') return empty;

  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return empty;
    const parsed = JSON.parse(raw);
    return { ...empty, ...parsed, isLoading: true };
  } catch {
    return empty;
  }
}

const initialState: AuthState = loadPersistedState();

function persist(state: AuthState) {
  localStorage.setItem(
    STORAGE_KEY,
    JSON.stringify({
      user: state.user,
      accessToken: state.accessToken,
      refreshToken: state.refreshToken,
      isAuthenticated: state.isAuthenticated,
    })
  );
}

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    // Called once on app mount after reading tokens from localStorage,
    // to end the loading/hydration phase without re-authenticating.
    hydrationComplete: (state) => {
      state.isLoading = false;
    },

    // Called after a real login/register response from the auth API
    setCredentials: (
      state,
      action: PayloadAction<{
        user: User;
        accessToken: string;
        refreshToken?: string;
      }>
    ) => {
      state.user = action.payload.user;
      state.accessToken = action.payload.accessToken;
      state.refreshToken = action.payload.refreshToken ?? null;
      state.isAuthenticated = true;
      state.isLoading = false;
      persist(state);
    },

    // Called when the axios interceptor refreshes the access token
    setAccessToken: (state, action: PayloadAction<string>) => {
      state.accessToken = action.payload;
      persist(state);
    },

    logout: (state) => {
      state.user = null;
      state.accessToken = null;
      state.refreshToken = null;
      state.isAuthenticated = false;
      state.isLoading = false;
      localStorage.removeItem(STORAGE_KEY);
    },
  },
});

export const { hydrationComplete, setCredentials, setAccessToken, logout } = authSlice.actions;

export const selectCurrentUser = (state: { auth: AuthState }) => state.auth.user;
export const selectCurrentRole = (state: { auth: AuthState }): Role | null =>
  state.auth.user?.role ?? null;
export const selectIsAuthenticated = (state: { auth: AuthState }) => state.auth.isAuthenticated;
export const selectAuthLoading = (state: { auth: AuthState }) => state.auth.isLoading;

export default authSlice.reducer;
