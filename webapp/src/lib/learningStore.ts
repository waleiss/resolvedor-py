import { writable } from 'svelte/store';
import {
  deleteInteractions,
  fetchLearningSummary,
  saveInteraction,
  type ApiInteractionEvent,
  type ApiProblemProgress
} from './api';
import { authStore, getAuthToken } from './authStore';

export type ProblemProgress = ApiProblemProgress;
export type InteractionEvent = ApiInteractionEvent;

export interface LearningState {
  problems: Record<string, ProblemProgress>;
  events: InteractionEvent[];
}

const MAX_EVENTS = 50;

function formatTime(date: Date): string {
  return date.toLocaleTimeString('pt-BR', {
    hour: '2-digit',
    minute: '2-digit'
  });
}

function emptyState(): LearningState {
  return { problems: {}, events: [] };
}

function createLearningStore() {
  const { subscribe, set, update } = writable<LearningState>(emptyState());
  let lastSyncedUserId: string | null = null;

  async function syncFromServer() {
    const token = getAuthToken();
    if (!token) {
      set(emptyState());
      return;
    }

    try {
      const summary = await fetchLearningSummary(token);
      set({
        problems: summary.problems ?? {},
        events: summary.events ?? []
      });
    } catch {
      // Keep current state if backend is momentarily unreachable
    }
  }

  // Sincroniza automaticamente ao trocar de usuário logado ou fazer logout
  authStore.subscribe((user) => {
    const nextUserId = user?.id ?? null;
    if (nextUserId === lastSyncedUserId) return;
    lastSyncedUserId = nextUserId;

    if (nextUserId) {
      syncFromServer();
    } else {
      set(emptyState());
    }
  });

  function pushEvent(
    type: 'acerto' | 'dica' | 'erro',
    problem: { id: string; title: string; topic: string },
    description: string
  ) {
    const now = new Date();
    const time = formatTime(now);
    const nowMs = now.getTime();

    // Atualização otimista imediata na UI
    update((state) => {
      const existing = state.problems[problem.id] ?? {
        problemId: problem.id,
        title: problem.title,
        topic: problem.topic,
        status: 'pendente' as const,
        successes: 0,
        errors: 0,
        hints: 0,
        updatedAt: nowMs
      };

      const updatedProblem: ProblemProgress = {
        ...existing,
        title: problem.title,
        topic: problem.topic,
        status: type === 'acerto' ? 'concluido' : existing.status,
        successes: existing.successes + (type === 'acerto' ? 1 : 0),
        errors: existing.errors + (type === 'erro' ? 1 : 0),
        hints: existing.hints + (type === 'dica' ? 1 : 0),
        updatedAt: nowMs
      };

      const optimisticEvent: InteractionEvent = {
        id: `local-${nowMs}-${Math.random().toString(36).slice(2, 7)}`,
        type,
        problemId: problem.id,
        problemTitle: problem.title,
        description,
        time,
        timestamp: nowMs
      };

      return {
        problems: {
          ...state.problems,
          [problem.id]: updatedProblem
        },
        events: [optimisticEvent, ...state.events].slice(0, MAX_EVENTS)
      };
    });

    const token = getAuthToken();
    if (!token) return;

    saveInteraction(token, {
      type,
      problemId: problem.id,
      problemTitle: problem.title,
      topic: problem.topic,
      description,
      time
    })
      .then((summary) => {
        set({
          problems: summary.problems ?? {},
          events: summary.events ?? []
        });
      })
      .catch(() => {
        // Optimistic update stays visible even if offline
      });
  }

  return {
    subscribe,

    syncFromServer,

    recordHintRequested(problem: { id: string; title: string; topic: string }, hintNumber: number) {
      pushEvent('dica', problem, `Pediu Dica #${hintNumber} em "${problem.title}"`);
    },

    recordEvaluationResult(
      problem: { id: string; title: string; topic: string },
      isSuccess: boolean,
      partialError: boolean = false
    ) {
      const description = isSuccess
        ? `Acertou "${problem.title}"`
        : partialError
          ? `Erro parcial em "${problem.title}"`
          : `Tentativa incorreta em "${problem.title}"`;
      pushEvent(isSuccess ? 'acerto' : 'erro', problem, description);
    },

    async clear() {
      set(emptyState());
      const token = getAuthToken();
      if (!token) return;
      try {
        await deleteInteractions(token);
      } catch {
        // Ignore network errors on clear
      }
    }
  };
}

export const learningStore = createLearningStore();
