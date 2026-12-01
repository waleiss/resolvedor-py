import { writable } from 'svelte/store';

export interface StudentProfile {
  id: string;
  name: string;
  email: string;
  birthDate: string;
  createdAt: string;
}

interface StoredStudent extends StudentProfile {
  passwordHash: string;
}

export interface AuthResult {
  ok: boolean;
  error?: string;
}

const USERS_STORAGE_KEY = 'tutoria:students:v1';
const SESSION_STORAGE_KEY = 'tutoria:session-student-id:v1';

function normalizeEmail(email: string): string {
  return email.trim().toLowerCase();
}

function toPublicProfile(student: StoredStudent): StudentProfile {
  return {
    id: student.id,
    name: student.name,
    email: student.email,
    birthDate: student.birthDate,
    createdAt: student.createdAt
  };
}

async function hashPassword(password: string): Promise<string> {
  if (typeof window !== 'undefined' && window.crypto?.subtle) {
    const encoded = new TextEncoder().encode(password);
    const digest = await window.crypto.subtle.digest('SHA-256', encoded);
    return Array.from(new Uint8Array(digest))
      .map((byte) => byte.toString(16).padStart(2, '0'))
      .join('');
  }

  // Fallback for non-secure contexts where crypto.subtle is unavailable
  let hash = 2166136261;
  for (let i = 0; i < password.length; i += 1) {
    hash ^= password.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return `fnv1a_${(hash >>> 0).toString(16)}`;
}

function readStoredUsers(): StoredStudent[] {
  if (typeof window === 'undefined') return [];
  try {
    const raw = window.localStorage.getItem(USERS_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as StoredStudent[]) : [];
  } catch {
    return [];
  }
}

function writeStoredUsers(users: StoredStudent[]) {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.setItem(USERS_STORAGE_KEY, JSON.stringify(users));
  } catch {
    // Ignore storage quota restrictions
  }
}

function readSessionId(): string | null {
  if (typeof window === 'undefined') return null;
  try {
    return window.localStorage.getItem(SESSION_STORAGE_KEY);
  } catch {
    return null;
  }
}

function writeSessionId(studentId: string | null) {
  if (typeof window === 'undefined') return;
  try {
    if (studentId) {
      window.localStorage.setItem(SESSION_STORAGE_KEY, studentId);
    } else {
      window.localStorage.removeItem(SESSION_STORAGE_KEY);
    }
  } catch {
    // Ignore storage restrictions
  }
}

function loadInitialUser(): StudentProfile | null {
  const sessionId = readSessionId();
  if (!sessionId) return null;
  const users = readStoredUsers();
  const match = users.find((u) => u.id === sessionId);
  return match ? toPublicProfile(match) : null;
}

function createAuthStore() {
  const { subscribe, set } = writable<StudentProfile | null>(loadInitialUser());

  return {
    subscribe,

    async register(payload: {
      name: string;
      email: string;
      birthDate: string;
      password: string;
    }): Promise<AuthResult> {
      const name = payload.name.trim();
      const email = normalizeEmail(payload.email);
      const birthDate = payload.birthDate.trim();
      const password = payload.password;

      if (name.length < 2) {
        return { ok: false, error: 'Informe seu nome completo.' };
      }
      if (!email || !email.includes('@')) {
        return { ok: false, error: 'Informe um e-mail válido.' };
      }
      if (!birthDate) {
        return { ok: false, error: 'Informe sua data de nascimento.' };
      }
      if (password.length < 6) {
        return { ok: false, error: 'A senha deve ter pelo menos 6 caracteres.' };
      }

      const users = readStoredUsers();
      if (users.some((u) => normalizeEmail(u.email) === email)) {
        return { ok: false, error: 'Já existe uma conta cadastrada com este e-mail.' };
      }

      const passwordHash = await hashPassword(password);
      const newStudent: StoredStudent = {
        id: `stu_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
        name,
        email,
        birthDate,
        createdAt: new Date().toISOString(),
        passwordHash
      };

      writeStoredUsers([...users, newStudent]);
      writeSessionId(newStudent.id);
      set(toPublicProfile(newStudent));
      return { ok: true };
    },

    async login(payload: { email: string; password: string }): Promise<AuthResult> {
      const email = normalizeEmail(payload.email);
      const password = payload.password;

      if (!email || !password) {
        return { ok: false, error: 'Preencha e-mail e senha para entrar.' };
      }

      const users = readStoredUsers();
      const candidate = users.find((u) => normalizeEmail(u.email) === email);
      if (!candidate) {
        return { ok: false, error: 'E-mail ou senha inválidos.' };
      }

      const providedHash = await hashPassword(password);
      if (candidate.passwordHash !== providedHash) {
        return { ok: false, error: 'E-mail ou senha inválidos.' };
      }

      writeSessionId(candidate.id);
      set(toPublicProfile(candidate));
      return { ok: true };
    },

    async updateProfile(payload: {
      name: string;
      email: string;
      birthDate: string;
    }): Promise<AuthResult> {
      const sessionId = readSessionId();
      if (!sessionId) {
        return { ok: false, error: 'Sessão expirada. Faça login novamente.' };
      }

      const name = payload.name.trim();
      const email = normalizeEmail(payload.email);
      const birthDate = payload.birthDate.trim();

      if (name.length < 2) {
        return { ok: false, error: 'Informe um nome válido.' };
      }
      if (!email || !email.includes('@')) {
        return { ok: false, error: 'Informe um e-mail válido.' };
      }
      if (!birthDate) {
        return { ok: false, error: 'Informe sua data de nascimento.' };
      }

      const users = readStoredUsers();
      const currentIndex = users.findIndex((u) => u.id === sessionId);
      if (currentIndex === -1) {
        return { ok: false, error: 'Conta não encontrada.' };
      }

      const emailTaken = users.some(
        (u) => u.id !== sessionId && normalizeEmail(u.email) === email
      );
      if (emailTaken) {
        return { ok: false, error: 'Este e-mail já está em uso por outra conta.' };
      }

      const updatedStudent: StoredStudent = {
        ...users[currentIndex],
        name,
        email,
        birthDate
      };

      const updatedUsers = [...users];
      updatedUsers[currentIndex] = updatedStudent;
      writeStoredUsers(updatedUsers);
      set(toPublicProfile(updatedStudent));
      return { ok: true };
    },

    async changePassword(payload: {
      currentPassword: string;
      newPassword: string;
    }): Promise<AuthResult> {
      const sessionId = readSessionId();
      if (!sessionId) {
        return { ok: false, error: 'Sessão expirada. Faça login novamente.' };
      }

      if (!payload.currentPassword) {
        return { ok: false, error: 'Informe sua senha atual.' };
      }
      if (payload.newPassword.length < 6) {
        return { ok: false, error: 'A nova senha deve ter pelo menos 6 caracteres.' };
      }

      const users = readStoredUsers();
      const currentIndex = users.findIndex((u) => u.id === sessionId);
      if (currentIndex === -1) {
        return { ok: false, error: 'Conta não encontrada.' };
      }

      const currentHash = await hashPassword(payload.currentPassword);
      if (users[currentIndex].passwordHash !== currentHash) {
        return { ok: false, error: 'Senha atual incorreta.' };
      }

      const newHash = await hashPassword(payload.newPassword);
      const updatedUsers = [...users];
      updatedUsers[currentIndex] = {
        ...users[currentIndex],
        passwordHash: newHash
      };

      writeStoredUsers(updatedUsers);
      return { ok: true };
    },

    logout() {
      writeSessionId(null);
      set(null);
    }
  };
}

export const authStore = createAuthStore();
