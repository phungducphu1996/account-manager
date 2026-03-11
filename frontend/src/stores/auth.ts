import { defineStore } from 'pinia';

import http, { setAuthToken } from '@/api/http';
import type { AuthResponse, User } from '@/types';

const STORAGE_KEY = 'etsy_manager_auth';

interface AuthState {
  token: string | null;
  user: User | null;
  initialized: boolean;
}

export const useAuthStore = defineStore('auth', {
  state: (): AuthState => ({
    token: null,
    user: null,
    initialized: false,
  }),
  getters: {
    isAuthenticated: (state) => Boolean(state.token && state.user),
    isAdmin: (state) => state.user?.role === 'admin',
  },
  actions: {
    hydrate() {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) {
        this.initialized = true;
        return;
      }

      try {
        const parsed = JSON.parse(raw) as { token: string; user: User };
        this.token = parsed.token;
        this.user = parsed.user;
        setAuthToken(this.token);
      } catch {
        this.logout();
      }

      this.initialized = true;
    },
    persist() {
      if (!this.token || !this.user) {
        localStorage.removeItem(STORAGE_KEY);
        return;
      }
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ token: this.token, user: this.user }));
    },
    async login(username: string, password: string) {
      const { data } = await http.post<AuthResponse>('/auth/login', { username, password });
      this.token = data.access_token;
      this.user = data.user;
      setAuthToken(this.token);
      this.persist();
      return data;
    },
    async refreshMe() {
      if (!this.token) {
        return;
      }
      try {
        const { data } = await http.get<User>('/me');
        this.user = data;
        this.persist();
      } catch {
        this.logout();
      }
    },
    logout() {
      this.token = null;
      this.user = null;
      setAuthToken(null);
      localStorage.removeItem(STORAGE_KEY);
    },
  },
});
