import type { Argument, ExperimentListItem, Experiment, SavedProblem } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:3001';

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

export async function evaluateSolution(
  premises: string[],
  conclusion: string,
  inferences: string[]
): Promise<{ log: string[] }> {
  const response = await fetch(`${API_BASE_URL}/evaluatejson`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ premises, conclusion, inferences }),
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
