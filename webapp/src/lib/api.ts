import type { Argument, ExperimentListItem, Experiment, SavedProblem } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:3001';

export async function submitToPipeline1(argument: Argument): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/pipeline1`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(argument),
  });

  if (!response.ok) {
    const errorBody = await response.text();
    
    throw new Error(`HTTP error! status: ${response.status}. Mensagem: ${errorBody}`);
  }

  return response.json();
}

export async function submitToPipeline2(argument: Argument): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/pipeline2`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(argument),
  });

  if (!response.ok) {
    const errorBody = await response.text();
    
    throw new Error(`HTTP error! status: ${response.status}. Mensagem: ${errorBody}`);
  }

  return response.json();
}

export async function getExperiments(): Promise<ExperimentListItem[]> {
  const response = await fetch(`${API_BASE_URL}/experiments`, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
    },
  });

  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`);
  }

  const data = await response.json();
  return data.experiments;
}

export async function getExperiment(filename: string): Promise<Experiment> {
  const response = await fetch(`${API_BASE_URL}/experiments/${filename}`, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
    },
  });

  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`);
  }

  return response.json();
}

export async function getExperimentsWithAnalysis(): Promise<Experiment[]> {
  const response = await fetch(`${API_BASE_URL}/experiments/full`, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
    },
  });

  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`);
  }

  const data = await response.json();
  return data.experiments;
}

export async function getProblems(): Promise<SavedProblem[]> {
  const response = await fetch(`${API_BASE_URL}/problems`, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
    },
  });

  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`);
  }

  const data = await response.json();
  return data.problems;
}

export async function getExperimentsSample(): Promise<Experiment[]> {
  const response = await fetch(`${API_BASE_URL}/experiments/evaluate`, {
    method: 'GET',
    headers: { 'Content-Type': 'application/json' },
  });
  if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
  const data = await response.json();
  return data.experiments;
}

export async function saveQualitativeEvaluation(filename: string, evaluator: string, metrics: { clareza: number, justificativa: number, consistencia: number }): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/experiments/${filename}/evaluate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ evaluator, ...metrics }),
  });
  if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
  return response.json();
}

export interface MediatorRoutingInfo {
  mode: 'syntactic' | 'semantic';
  method?: string | null;
  reason: string;
}

export interface EvaluateSolutionResponse {
  log: string[];
  is_fully_correct?: boolean;
  conclusion_reached?: boolean;
  detected_mode?: 'syntactic' | 'semantic';
  semantic_method?: 'truth_table' | 'refutation' | null;
  mediator_routing?: MediatorRoutingInfo;
}

export async function evaluateSolution(
  premises: string[],
  conclusion: string,
  inferences: string[],
  options?: { token?: string | null; problemId?: string; problemTitle?: string }
): Promise<EvaluateSolutionResponse> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (options?.token) {
    headers.Authorization = `Bearer ${options.token}`;
  }

  const response = await fetch(`${API_BASE_URL}/evaluatejson`, {
    method: 'POST',
    headers,
    body: JSON.stringify({
      premises,
      conclusion,
      inferences,
      problemId: options?.problemId,
      problemTitle: options?.problemTitle,
    }),
  });

  if (!response.ok) {
    const errorBody = await response.text();
    throw new Error(`Erro ${response.status}: ${errorBody}`);
  }

  return response.json();
}

export async function createProblem(payload: {
  description: string;
  sentences: string[];
  conclusion: string;
  difficulty?: string;
}): Promise<{ success: boolean; problem?: SavedProblem; error?: string }> {
  const response = await fetch(`${API_BASE_URL}/problems`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorBody = await response.text();
    throw new Error(`Erro ${response.status}: ${errorBody}`);
  }

  return response.json();
}

export interface ApiStudentProfile {
  id: string;
  name: string;
  email: string;
  birthDate: string;
  createdAt: string;
}

export interface ApiProblemProgress {
  problemId: string;
  title: string;
  topic: string;
  status: 'concluido' | 'pendente';
  successes: number;
  errors: number;
  hints: number;
  updatedAt: number;
}

export interface ApiInteractionEvent {
  id: string;
  type: 'acerto' | 'dica' | 'erro';
  problemId: string;
  problemTitle: string;
  description: string;
  time: string;
  timestamp: number;
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function parseErrorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const data = await response.json();
    if (data && typeof data.error === 'string' && data.error.trim()) {
      return data.error;
    }
  } catch {
    // Ignore invalid JSON error bodies
  }
  return fallback;
}

function authHeaders(token: string): Record<string, string> {
  return {
    'Content-Type': 'application/json',
    Authorization: `Bearer ${token}`,
  };
}

export async function registerStudent(payload: {
  name: string;
  email: string;
  birthDate: string;
  password: string;
}): Promise<{ token: string; user: ApiStudentProfile }> {
  const response = await fetch(`${API_BASE_URL}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new ApiError(
      await parseErrorMessage(response, 'Não foi possível concluir o cadastro.'),
      response.status
    );
  }
  return response.json();
}

export async function loginStudent(payload: {
  email: string;
  password: string;
}): Promise<{ token: string; user: ApiStudentProfile }> {
  const response = await fetch(`${API_BASE_URL}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new ApiError(
      await parseErrorMessage(response, 'E-mail ou senha inválidos.'),
      response.status
    );
  }
  return response.json();
}

export async function fetchCurrentStudent(token: string): Promise<{ user: ApiStudentProfile }> {
  const response = await fetch(`${API_BASE_URL}/auth/me`, {
    method: 'GET',
    headers: authHeaders(token),
  });

  if (!response.ok) {
    throw new ApiError(
      await parseErrorMessage(response, 'Sessão expirada.'),
      response.status
    );
  }
  return response.json();
}

export async function updateStudentProfile(
  token: string,
  payload: { name: string; email: string; birthDate: string }
): Promise<{ user: ApiStudentProfile }> {
  const response = await fetch(`${API_BASE_URL}/auth/profile`, {
    method: 'PUT',
    headers: authHeaders(token),
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new ApiError(
      await parseErrorMessage(response, 'Não foi possível atualizar o perfil.'),
      response.status
    );
  }
  return response.json();
}

export async function updateStudentPassword(
  token: string,
  payload: { currentPassword: string; newPassword: string }
): Promise<{ success: boolean }> {
  const response = await fetch(`${API_BASE_URL}/auth/password`, {
    method: 'PUT',
    headers: authHeaders(token),
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new ApiError(
      await parseErrorMessage(response, 'Não foi possível alterar a senha.'),
      response.status
    );
  }
  return response.json();
}

export async function fetchLearningSummary(
  token: string
): Promise<{ problems: Record<string, ApiProblemProgress>; events: ApiInteractionEvent[] }> {
  const response = await fetch(`${API_BASE_URL}/interactions`, {
    method: 'GET',
    headers: authHeaders(token),
  });

  if (!response.ok) {
    throw new ApiError(
      await parseErrorMessage(response, 'Erro ao carregar histórico.'),
      response.status
    );
  }
  return response.json();
}

export async function saveInteraction(
  token: string,
  payload: {
    type: 'acerto' | 'dica' | 'erro';
    problemId: string;
    problemTitle: string;
    topic: string;
    description: string;
    time: string;
  }
): Promise<{
  event: ApiInteractionEvent;
  problems: Record<string, ApiProblemProgress>;
  events: ApiInteractionEvent[];
}> {
  const response = await fetch(`${API_BASE_URL}/interactions`, {
    method: 'POST',
    headers: authHeaders(token),
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new ApiError(
      await parseErrorMessage(response, 'Erro ao salvar interação.'),
      response.status
    );
  }
  return response.json();
}

export async function deleteInteractions(
  token: string
): Promise<{ problems: Record<string, ApiProblemProgress>; events: ApiInteractionEvent[] }> {
  const response = await fetch(`${API_BASE_URL}/interactions`, {
    method: 'DELETE',
    headers: authHeaders(token),
  });

  if (!response.ok) {
    throw new ApiError(
      await parseErrorMessage(response, 'Erro ao limpar histórico.'),
      response.status
    );
  }
  return response.json();
}

export interface GuideChatPayload {
  problemId?: string;
  problemTitle: string;
  premises: string[];
  conclusion: string;
  userMessage: string;
  history: Array<{ sender: 'agent' | 'student'; text: string }>;
  lastAttemptSolution?: string;
  lastEvaluationErrors?: string[];
  hintNumber: number;
}

export interface GuideChatResponse {
  reply: string;
  mode: 'llm' | 'fallback';
  provider: string;
  model: string;
  reasoning_mode?: 'syntactic' | 'semantic';
  assistant_stage?: 'comprehension' | 'planning' | 'development' | 'verification';
  used_reasoning_errors?: boolean;
}

export async function askGuideAgent(
  payload: GuideChatPayload,
  token?: string | null
): Promise<GuideChatResponse> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}/guide/chat`, {
    method: 'POST',
    headers,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new ApiError(
      await parseErrorMessage(response, 'Erro ao consultar o Agente Guia.'),
      response.status
    );
  }
  return response.json();
}
