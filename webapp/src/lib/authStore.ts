import { writable } from 'svelte/store';
import {
  ApiError,
  fetchCurrentStudent,
  loginStudent,
  registerStudent,
  updateStudentPassword,
  updateStudentProfile,
  type ApiStudentProfile
} from './api';

export type StudentProfile = ApiStudentProfile;

export interface AuthResult {
  ok: boolean;
  error?: string;
}

interface StoredSession {
  token: string;
  user: StudentProfile;
}

const SESSION_STORAGE_KEY = 'tutoria:auth-session:v2';

function readStoredSession(): StoredSession | null {
  if (typeof window === 'undefined') return null;
  try {
    const raw = window.localStorage.getItem(SESSION_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<StoredSession>;
    if (parsed.token && parsed.user?.id) {
      return { token: parsed.token, user: parsed.user };
    }
    return null;
  } catch {
    return null;
  }
}

function writeStoredSession(session: StoredSession | null) {
  if (typeof window === 'undefined') return;
  try {
    if (session) {
      window.localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(session));
    } else {
      window.localStorage.removeItem(SESSION_STORAGE_KEY);
    }
  } catch {
    // Ignore storage quota restrictions
  }
}

function formatError(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  if (err instanceof TypeError) {
    return 'Não foi possível conectar ao servidor. Verifique se o backend Flask está rodando.';
  }
  if (err instanceof Error && err.message) return err.message;
  return fallback;
}

let activeToken: string | null = null;

export function getAuthToken(): string | null {
  return activeToken;
}

function createAuthStore() {
  const initialSession = readStoredSession();
  activeToken = initialSession?.token ?? null;

  const { subscribe, set } = writable<StudentProfile | null>(initialSession?.user ?? null);

  function saveSession(token: string, user: StudentProfile) {
    activeToken = token;
    writeStoredSession({ token, user });
    set(user);
  }

  function clearSession() {
    activeToken = null;
    writeStoredSession(null);
    set(null);
  }

  // Revalida o token no backend silenciosamente ao iniciar o app
  if (initialSession?.token && typeof window !== 'undefined') {
    fetchCurrentStudent(initialSession.token)
      .then(({ user }) => {
        if (activeToken === initialSession.token) {
          saveSession(initialSession.token, user);
        }
      })
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) {
          clearSession();
        }
      });
  }

  return {
    subscribe,

    async register(payload: {
      name: string;
      email: string;
      birthDate: string;
      password: string;
    }): Promise<AuthResult> {
      try {
        const { token, user } = await registerStudent(payload);
        saveSession(token, user);
        return { ok: true };
      } catch (err) {
        return { ok: false, error: formatError(err, 'Não foi possível concluir o cadastro.') };
      }
    },

    async login(payload: { email: string; password: string }): Promise<AuthResult> {
      try {
        const { token, user } = await loginStudent(payload);
        saveSession(token, user);
        return { ok: true };
      } catch (err) {
        return { ok: false, error: formatError(err, 'E-mail ou senha inválidos.') };
      }
    },

    async updateProfile(payload: {
      name: string;
      email: string;
      birthDate: string;
    }): Promise<AuthResult> {
      if (!activeToken) {
        return { ok: false, error: 'Sessão expirada. Faça login novamente.' };
      }
      try {
        const { user } = await updateStudentProfile(activeToken, payload);
        saveSession(activeToken, user);
        return { ok: true };
      } catch (err) {
        if (err instanceof ApiError && err.status === 401) {
          clearSession();
        }
        return { ok: false, error: formatError(err, 'Erro ao atualizar os dados.') };
      }
    },

    async changePassword(payload: {
      currentPassword: string;
      newPassword: string;
    }): Promise<AuthResult> {
      if (!activeToken) {
        return { ok: false, error: 'Sessão expirada. Faça login novamente.' };
      }
      try {
        await updateStudentPassword(activeToken, payload);
        return { ok: true };
      } catch (err) {
        if (err instanceof ApiError && err.status === 401) {
          clearSession();
        }
        return { ok: false, error: formatError(err, 'Erro ao alterar a senha.') };
      }
    },

    logout() {
      clearSession();
    }
  };
}

export const authStore = createAuthStore();
