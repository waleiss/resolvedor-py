import { writable } from 'svelte/store';

export interface ProblemProgress {
  problemId: string;
  title: string;
  topic: string;
  status: 'concluido' | 'pendente';
  successes: number;
  errors: number;
  hints: number;
  updatedAt: number;
}

export interface InteractionEvent {
  id: string;
  type: 'acerto' | 'dica' | 'erro';
  problemId: string;
  problemTitle: string;
  description: string;
  time: string;
  timestamp: number;
}

export interface LearningState {
  problems: Record<string, ProblemProgress>;
  events: InteractionEvent[];
}

const STORAGE_KEY = 'tutoria:learning-progress:v1';
const MAX_EVENTS = 50;

function formatTime(date: Date): string {
  return date.toLocaleTimeString('pt-BR', {
    hour: '2-digit',
    minute: '2-digit'
  });
}

function loadInitialState(): LearningState {
  if (typeof window === 'undefined') {
    return { problems: {}, events: [] };
  }

  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return { problems: {}, events: [] };
    const parsed = JSON.parse(raw) as Partial<LearningState>;
    return {
      problems: parsed.problems && typeof parsed.problems === 'object' ? parsed.problems : {},
      events: Array.isArray(parsed.events) ? parsed.events : []
    };
  } catch {
    return { problems: {}, events: [] };
  }
}

function persistState(state: LearningState) {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Ignore quota or storage restrictions gracefully
  }
}

function createLearningStore() {
  const { subscribe, set, update } = writable<LearningState>(loadInitialState());

  function mutate(updater: (current: LearningState) => LearningState) {
    update((current) => {
      const next = updater(current);
      persistState(next);
      return next;
    });
  }

  return {
    subscribe,
    recordHintRequested(problem: { id: string; title: string; topic: string }, hintNumber: number) {
      const now = new Date();
      mutate((state) => {
        const existing = state.problems[problem.id] ?? {
          problemId: problem.id,
          title: problem.title,
          topic: problem.topic,
          status: 'pendente' as const,
          successes: 0,
          errors: 0,
          hints: 0,
          updatedAt: now.getTime()
        };

        const updatedProblem: ProblemProgress = {
          ...existing,
          title: problem.title,
          topic: problem.topic,
          hints: existing.hints + 1,
          updatedAt: now.getTime()
        };

        const event: InteractionEvent = {
          id: `hint-${now.getTime()}-${Math.random().toString(36).slice(2, 7)}`,
          type: 'dica',
          problemId: problem.id,
          problemTitle: problem.title,
          description: `Pediu Dica #${hintNumber} em "${problem.title}"`,
          time: formatTime(now),
          timestamp: now.getTime()
        };

        return {
          problems: {
            ...state.problems,
            [problem.id]: updatedProblem
          },
          events: [event, ...state.events].slice(0, MAX_EVENTS)
        };
      });
    },
    recordEvaluationResult(
      problem: { id: string; title: string; topic: string },
      isSuccess: boolean,
      partialError: boolean = false
    ) {
      const now = new Date();
      mutate((state) => {
        const existing = state.problems[problem.id] ?? {
          problemId: problem.id,
          title: problem.title,
          topic: problem.topic,
          status: 'pendente' as const,
          successes: 0,
          errors: 0,
          hints: 0,
          updatedAt: now.getTime()
        };

        const updatedProblem: ProblemProgress = {
          ...existing,
          title: problem.title,
          topic: problem.topic,
          status: isSuccess ? 'concluido' : existing.status,
          successes: existing.successes + (isSuccess ? 1 : 0),
          errors: existing.errors + (isSuccess ? 0 : 1),
          updatedAt: now.getTime()
        };

        const event: InteractionEvent = {
          id: `eval-${now.getTime()}-${Math.random().toString(36).slice(2, 7)}`,
          type: isSuccess ? 'acerto' : 'erro',
          problemId: problem.id,
          problemTitle: problem.title,
          description: isSuccess
            ? `Acertou "${problem.title}"`
            : partialError
              ? `Erro parcial em "${problem.title}"`
              : `Tentativa incorreta em "${problem.title}"`,
          time: formatTime(now),
          timestamp: now.getTime()
        };

        return {
          problems: {
            ...state.problems,
            [problem.id]: updatedProblem
          },
          events: [event, ...state.events].slice(0, MAX_EVENTS)
        };
      });
    },
    clear() {
      const empty: LearningState = { problems: {}, events: [] };
      persistState(empty);
      set(empty);
    }
  };
}

export const learningStore = createLearningStore();
