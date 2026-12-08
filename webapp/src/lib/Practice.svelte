<script lang="ts">
import { onMount } from 'svelte';
import type { SavedProblem } from '../types';
import { evaluateSolution, getProblems, submitToPipeline1, submitToPipeline2 } from './api';
import { getAuthToken } from './authStore';
import { learningStore } from './learningStore';
import TutorHeader from './TutorHeader.svelte';
import GuideChatWidget, { type GuideProblemContext } from './GuideChatWidget.svelte';
import ProblemBankModal from './ProblemBankModal.svelte';
import ManualProblemModal, { type CustomProblemInput } from './ManualProblemModal.svelte';
import TutorResultsPanel, { type TutorFeedback } from './TutorResultsPanel.svelte';
import tutorBookIcon from '../assets/tutor-book-icon.svg';
import tutorRefreshIcon from '../assets/tutor-refresh-icon.svg';

interface ActiveChallenge {
  id: string;
  numberLabel: string;
  title: string;
  premises: string[];
  conclusion: string;
  difficulty: string;
  source: 'bank' | 'manual' | 'fallback';
}

const FALLBACK_PROBLEMS: SavedProblem[] = [
  {
    id: 'local-1',
    description: 'Dedução Direta com Modus Ponens',
    sentences: ['p → q', 'p'],
    conclusion: 'q',
    difficulty: 'easy',
    created_at: ''
  },
  {
    id: 'local-2',
    description: 'Encadeamento com Silogismo Hipotético',
    sentences: ['p → q', 'q → r', 'p'],
    conclusion: 'r',
    difficulty: 'medium',
    created_at: ''
  },
  {
    id: 'local-3',
    description: 'Refutação com Modus Tollens e Silogismo Disjuntivo',
    sentences: ['p ∨ q', 'p → r', '¬r'],
    conclusion: 'q',
    difficulty: 'hard',
    created_at: ''
  }
];

const logicalSymbols = [
  { symbol: '¬', label: 'Negação (Ctrl+Alt+1)', shortcut: '1' },
  { symbol: '∧', label: 'Conjunção (Ctrl+Alt+2)', shortcut: '2' },
  { symbol: '∨', label: 'Disjunção (Ctrl+Alt+3)', shortcut: '3' },
  { symbol: '→', label: 'Implicação (Ctrl+Alt+4)', shortcut: '4' },
  { symbol: '↔', label: 'Bi-implicação (Ctrl+Alt+5)', shortcut: '5' },
  { symbol: '(', label: 'Parêntese esquerdo', shortcut: null },
  { symbol: ')', label: 'Parêntese direito', shortcut: null }
];

let bankProblems = $state<SavedProblem[]>([]);
let bankLoading = $state(false);
let bankError = $state<string | null>(null);
let currentBankIndex = $state(0);

let currentChallenge = $state<ActiveChallenge>({
  id: FALLBACK_PROBLEMS[0].id,
  numberLabel: 'Desafio #1',
  title: FALLBACK_PROBLEMS[0].description,
  premises: FALLBACK_PROBLEMS[0].sentences,
  conclusion: FALLBACK_PROBLEMS[0].conclusion,
  difficulty: FALLBACK_PROBLEMS[0].difficulty,
  source: 'fallback'
});

let solutionText = $state('');
let solutionTextarea = $state<HTMLTextAreaElement | null>(null);
let submitting = $state<'sti' | 'p1' | 'p2' | null>(null);
let submitError = $state<string | null>(null);
let feedback = $state<TutorFeedback | null>(null);
let lastAttemptSolution = $state('');
let lastEvaluationErrors = $state<string[]>([]);

let chatOpen = $state(false);
let bankModalOpen = $state(false);
let manualModalOpen = $state(false);

const difficultyLabel = $derived.by(() => {
  const key = currentChallenge.difficulty.toLowerCase();
  if (key === 'easy') return 'Fácil';
  if (key === 'hard') return 'Difícil';
  return 'Médio';
});

const guideContext = $derived<GuideProblemContext>({
  id: currentChallenge.id,
  title: currentChallenge.title,
  premises: currentChallenge.premises,
  conclusion: currentChallenge.conclusion,
  difficulty: currentChallenge.difficulty,
  lastAttemptSolution,
  lastEvaluationErrors
});

function setChallengeFromProblem(problem: SavedProblem, index: number, source: 'bank' | 'fallback') {
  currentBankIndex = index;
  currentChallenge = {
    id: problem.id,
    numberLabel: `Desafio #${index + 1}`,
    title: problem.description,
    premises: problem.sentences,
    conclusion: problem.conclusion,
    difficulty: problem.difficulty || 'medium',
    source
  };
  solutionText = '';
  submitError = null;
  feedback = null;
  lastAttemptSolution = '';
  lastEvaluationErrors = [];
}

async function loadProblemsFromBank(preserveCurrent: boolean = false) {
  bankLoading = true;
  bankError = null;
  try {
    const loaded = await getProblems();
    bankProblems = loaded;
    if (loaded.length > 0 && !preserveCurrent) {
      setChallengeFromProblem(loaded[0], 0, 'bank');
    }
  } catch (err) {
    bankError =
      err instanceof Error
        ? `Servidor indisponível (${err.message}). Exibindo desafios de exemplo locais.`
        : 'Não foi possível carregar o banco de problemas.';
  } finally {
    bankLoading = false;
  }
}

function handleGenerateNextProblem() {
  const pool = bankProblems.length > 0 ? bankProblems : FALLBACK_PROBLEMS;
  const source: 'bank' | 'fallback' = bankProblems.length > 0 ? 'bank' : 'fallback';
  const nextIndex = pool.length > 1 ? (currentBankIndex + 1) % pool.length : 0;
  setChallengeFromProblem(pool[nextIndex], nextIndex, source);
}

function handleSelectFromBank(problem: SavedProblem, index: number) {
  setChallengeFromProblem(problem, index, 'bank');
  bankModalOpen = false;
}

function handleApplyManualProblem(data: CustomProblemInput) {
  if (data.savedProblem) {
    bankProblems = [data.savedProblem, ...bankProblems];
    setChallengeFromProblem(data.savedProblem, 0, 'bank');
  } else {
    currentChallenge = {
      id: `manual-${Date.now()}`,
      numberLabel: 'Desafio Manual',
      title: data.title,
      premises: data.sentences,
      conclusion: data.conclusion,
      difficulty: data.difficulty,
      source: 'manual'
    };
    solutionText = '';
    submitError = null;
    feedback = null;
    lastAttemptSolution = '';
    lastEvaluationErrors = [];
  }
  manualModalOpen = false;
}

function insertSymbol(symbol: string) {
  const textarea = solutionTextarea;
  if (!textarea) return;

  const start = textarea.selectionStart ?? solutionText.length;
  const end = textarea.selectionEnd ?? solutionText.length;
  solutionText = solutionText.slice(0, start) + symbol + solutionText.slice(end);
  const newPos = start + symbol.length;

  requestAnimationFrame(() => {
    textarea.focus();
    textarea.setSelectionRange(newPos, newPos);
  });
}

async function handleEvaluateSolution() {
  submitError = null;
  const lines = solutionText
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean);

  if (lines.length === 0) {
    submitError =
      'Digite pelo menos um passo em "Sua Solução Final" antes de enviar ao STI, ou use Pipeline 1 / Pipeline 2 para resolver automaticamente.';
    return;
  }

  submitting = 'sti';
  try {
    const response = await evaluateSolution(
      currentChallenge.premises,
      currentChallenge.conclusion,
      lines,
      {
        token: getAuthToken(),
        problemId: currentChallenge.id,
        problemTitle: currentChallenge.title
      }
    );
    const evalLog = response.log ?? [];
    feedback = {
      kind: 'evaluation',
      log: evalLog,
      detectedMode: response.detected_mode,
      semanticMethod: response.semantic_method ?? null,
      mediatorRouting: response.mediator_routing
    };

    const lowerLines = evalLog.map((entry) => entry.toLowerCase());
    const hasInvalid = lowerLines.some(
      (entry) =>
        entry.includes('inválid') ||
        entry.includes('erro') ||
        entry.includes('incorreto') ||
        entry.includes('incompleta') ||
        entry.includes('não alcançada') ||
        entry.includes('inexistente')
    );
    const hasValid = lowerLines.some(
      (entry) => entry.includes('inferência válida') || entry.includes('válida') || entry.includes('válido')
    );
    const reachedConclusion = lowerLines.some(
      (entry) => entry.includes('conclusão alcançada') || entry.includes('sucesso')
    );
    const isSuccess =
      typeof response.is_fully_correct === 'boolean'
        ? response.is_fully_correct
        : evalLog.length > 0 && !hasInvalid && (reachedConclusion || hasValid);

    if (!isSuccess) {
      lastAttemptSolution = solutionText.trim();
      lastEvaluationErrors =
        evalLog.length > 0
          ? evalLog
          : ['Nenhum passo válido reconhecido. Revise o formato sintático ou semântico.'];
    } else {
      lastAttemptSolution = '';
      lastEvaluationErrors = [];
    }

    learningStore.recordEvaluationResult(
      {
        id: currentChallenge.id,
        title: currentChallenge.title,
        topic: `Lógica Proposicional • ${difficultyLabel}`
      },
      isSuccess,
      hasValid && hasInvalid
    );
  } catch (err) {
    submitError = err instanceof Error ? err.message : 'Erro ao avaliar solução no servidor.';
  } finally {
    submitting = null;
  }
}

async function handleRunPipeline(pipeline: 1 | 2) {
  submitError = null;
  submitting = pipeline === 1 ? 'p1' : 'p2';
  try {
    const argument = {
      sentences: currentChallenge.premises,
      conclusion: currentChallenge.conclusion,
      problem_id: currentChallenge.source === 'bank' ? currentChallenge.id : undefined,
      difficulty: currentChallenge.difficulty
    };
    const data =
      pipeline === 1
        ? await submitToPipeline1(argument)
        : await submitToPipeline2(argument);
    feedback = {
      kind: 'pipeline',
      pipeline,
      data
    };
  } catch (err) {
    submitError = err instanceof Error ? err.message : `Erro ao executar Pipeline ${pipeline}.`;
  } finally {
    submitting = null;
  }
}

onMount(() => {
  // Verifica se veio prefill da rota /problemas (#/pratica?sentences=...&conclusion=...)
  const hash = window.location.hash;
  const queryString = hash.split('?')[1];
  let hasPrefill = false;

  if (queryString) {
    const params = new URLSearchParams(queryString);
    const prefillSentences = params.get('sentences');
    const prefillConclusion = params.get('conclusion');

    if (prefillSentences && prefillConclusion) {
      try {
        const parsed = JSON.parse(prefillSentences);
        if (Array.isArray(parsed) && parsed.length > 0) {
          hasPrefill = true;
          currentChallenge = {
            id: `prefill-${Date.now()}`,
            numberLabel: 'Desafio Selecionado',
            title: `${parsed.join(', ')} ⊢ ${prefillConclusion}`,
            premises: parsed,
            conclusion: prefillConclusion,
            difficulty: 'medium',
            source: 'manual'
          };
        }
      } catch (err) {
        console.error('Erro ao ler parâmetros do problema:', err);
      }
    }
  }

  loadProblemsFromBank(hasPrefill);

  const handleShortcut = (event: KeyboardEvent) => {
    if (event.ctrlKey && event.altKey && document.activeElement === solutionTextarea) {
      const match = logicalSymbols.find((item) => item.shortcut === event.key);
      if (match) {
        event.preventDefault();
        insertSymbol(match.symbol);
      }
    }
  };

  window.addEventListener('keydown', handleShortcut);
  return () => window.removeEventListener('keydown', handleShortcut);
});
</script>

<div class="tutor-env flex-1 w-full flex flex-col bg-[#f8fafc] text-[#0f172a]">
  <TutorHeader challengeLabel={currentChallenge.numberLabel} />

  <main class="flex-1 flex flex-col items-center justify-center px-4 sm:px-8 py-8 pb-24">
    <div class="w-full max-w-[768px] flex flex-col gap-5">
      <!-- Barra discreta de ações do sistema -->
      <div class="flex flex-wrap items-center justify-between gap-2">
        <a
          href="#/"
          class="inline-flex items-center gap-1.5 text-[12px] leading-[16px] font-medium text-[#64748b] hover:text-[#0f172a] transition-colors"
        >
          <span aria-hidden="true">←</span>
          <span>Voltar ao início</span>
        </a>

        <div class="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onclick={() => (bankModalOpen = true)}
            class="inline-flex items-center gap-1.5 bg-white hover:bg-[#eff6ff] border border-[#e2e8f0] hover:border-[#bfdbfe] rounded-full px-3 py-1.5 text-[12px] leading-[16px] font-medium text-[#334155] hover:text-[#1d4ed8] shadow-[0_1px_1px_rgba(0,0,0,0.03)] transition-colors cursor-pointer"
          >
            <span aria-hidden="true">📚</span>
            <span>
              Banco de Problemas{bankProblems.length > 0 ? ` (${bankProblems.length})` : ''}
            </span>
          </button>

          <button
            type="button"
            onclick={() => (manualModalOpen = true)}
            class="inline-flex items-center gap-1.5 bg-white hover:bg-[#eff6ff] border border-[#e2e8f0] hover:border-[#bfdbfe] rounded-full px-3 py-1.5 text-[12px] leading-[16px] font-medium text-[#334155] hover:text-[#1d4ed8] shadow-[0_1px_1px_rgba(0,0,0,0.03)] transition-colors cursor-pointer"
          >
            <span aria-hidden="true">✏️</span>
            <span>Criar Problema Manual</span>
          </button>
        </div>
      </div>

      <!-- Card Principal do Agente Tutor (Tela 02 Figma) -->
      <section
        aria-label="Card do Agente Tutor Inteligente"
        class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_2px_0px_rgba(0,0,0,0.05)] overflow-hidden w-full"
      >
        <!-- Cabeçalho Azul do Tutor -->
        <div
          class="bg-[#2563eb] px-[20px] py-[16px] flex flex-wrap items-center justify-between gap-3 w-full"
        >
          <div class="flex items-center gap-[12px]">
            <div
              class="bg-white/15 rounded-[12px] size-[40px] flex items-center justify-center shrink-0"
              aria-hidden="true"
            >
              <img
                src={tutorBookIcon}
                alt=""
                width="24"
                height="24"
                class="block w-[24px] h-[24px] shrink-0"
              />
            </div>

            <div class="flex flex-col">
              <h1 class="font-semibold text-[16px] leading-[20px] text-white">
                Agente Tutor Inteligente
              </h1>
              <p class="font-normal text-[12px] leading-[16px] text-[#dbeafe]">
                Sistema Tutor de Lógica Proposicional
              </p>
            </div>
          </div>

          <button
            type="button"
            onclick={handleGenerateNextProblem}
            disabled={bankLoading}
            class="bg-white hover:bg-[#eff6ff] disabled:opacity-60 shadow-[0px_1px_1px_rgba(0,0,0,0.05)] inline-flex items-center gap-[6px] px-[14px] py-[8px] rounded-[12px] font-semibold text-[14px] leading-[20px] text-[#1d4ed8] transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-[#2563eb]"
          >
            <img
              src={tutorRefreshIcon}
              alt=""
              width="16"
              height="16"
              class="block w-[16px] h-[16px] shrink-0 {bankLoading ? 'animate-spin' : ''}"
            />
            <span>Gerar Problema</span>
          </button>
        </div>

        <!-- Corpo do Desafio -->
        <div class="p-[24px] flex flex-col gap-[20px] w-full">
          <!-- Cabeçalho do Desafio + Bloco Escuro -->
          <div class="flex flex-col gap-[4px] w-full">
            <div class="flex flex-wrap items-center justify-between gap-2 w-full">
              <span
                class="font-semibold text-[12px] leading-[16px] tracking-[0.6px] uppercase text-[#2563eb]"
              >
                {currentChallenge.source === 'manual' ? 'Desafio Personalizado' : 'Desafio Gerado'}
              </span>

              <span
                class="bg-[#f1f5f9] px-[10px] py-[2px] rounded-full font-medium text-[12px] leading-[16px] text-[#475569]"
              >
                Lógica Proposicional • {difficultyLabel}
              </span>
            </div>

            <h2 class="font-bold text-[18px] leading-[28px] text-[#0f172a] w-full">
              {currentChallenge.title}
            </h2>

            <div
              class="mt-1 bg-[#f8fafc] border border-[#e2e8f0]/80 rounded-[12px] px-[16px] pt-[20px] pb-[16px] flex flex-col gap-[12px] w-full"
            >
              <p class="font-normal text-[15px] leading-[24px] text-[#334155]">
                Verifique a validade do argumento abaixo por <strong>Dedução Natural (⊢)</strong> ou por <strong>Consequência Lógica (⊨)</strong>:
              </p>

              <div
                class="bg-[#0f172a] rounded-[8px] p-[14px] font-mono text-[14px] leading-[22px] text-[#f1f5f9] space-y-1 overflow-x-auto"
              >
                {#each currentChallenge.premises as premise, idx}
                  <div>
                    <span class="text-[#94a3b8] select-none">({idx + 1})</span> {premise}
                  </div>
                {/each}
                <div class="pt-2 mt-2 border-t border-white/10 text-[#93c5fd] font-semibold">
                  ∴ {currentChallenge.conclusion}
                </div>
              </div>
            </div>
          </div>

          <!-- Input de Resposta -->
          <div class="flex flex-col gap-[8px] w-full">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <label
                for="solution-input"
                class="font-semibold text-[14px] leading-[20px] text-[#1e293b]"
              >
                Sua Solução Final:
              </label>

              <!-- Barra compacta de símbolos lógicos (visual claro Figma) -->
              <div
                role="toolbar"
                aria-label="Teclado de símbolos lógicos"
                class="flex flex-wrap items-center gap-1"
              >
                {#each logicalSymbols as item}
                  <button
                    type="button"
                    onclick={() => insertSymbol(item.symbol)}
                    title={item.label}
                    class="px-2 py-0.5 rounded-[6px] bg-[#f1f5f9] hover:bg-[#eff6ff] hover:text-[#1d4ed8] border border-[#e2e8f0] hover:border-[#bfdbfe] font-mono text-[13px] font-semibold text-[#334155] transition-colors cursor-pointer"
                  >
                    {item.symbol}
                  </button>
                {/each}
              </div>
            </div>

            <textarea
              id="solution-input"
              bind:this={solutionTextarea}
              bind:value={solutionText}
              rows={4}
              placeholder={`Digite sua solução sintática (⊢) ou semântica (⊨) — o Mediador detecta o módulo automaticamente:\n• Sintático: (${currentChallenge.premises.length + 1}) | ${currentChallenge.conclusion} | Modus Ponens | 1, 2\n• Semântico (Tabela): p | q | p → q | p | q  (linhas V/F + Veredito: Válido)\n• Semântico (Refutação): (1) | v(p → q) = V | Premissa 1 |`}
              class="w-full min-h-[104px] bg-white border border-[#cbd5e1] rounded-[12px] px-[16px] py-[12px] text-[14px] leading-[20px] font-mono text-[#0f172a] placeholder:text-[#94a3b8] placeholder:font-sans focus:outline-none focus:border-[#2563eb] focus:ring-2 focus:ring-[#2563eb]/20 resize-y"
            ></textarea>

            <p class="text-[11px] leading-[16px] text-[#64748b]">
              <strong>Sintático:</strong> <code class="font-mono text-[#334155]">(N) | expr | Regra | linhas</code> ·
              <strong>Semântico:</strong> tabela-verdade (<code class="font-mono text-[#334155]">V | F</code> + <code class="font-mono text-[#334155]">Veredito: Válido/Inválido</code>) ou refutação (<code class="font-mono text-[#334155]">(N) | v(expr) = V/F | Justificativa | refs</code>) · Atalhos: <code class="font-mono text-[#334155]">Ctrl+Alt+1..5</code>
            </p>

            {#if submitError}
              <div
                role="alert"
                class="bg-[#fef2f2] border border-[#fecaca] rounded-[10px] px-3.5 py-2.5 text-[12px] leading-[18px] text-[#b91c1c]"
              >
                {submitError}
              </div>
            {/if}

            <!-- Rodapé de Ações -->
            <div class="flex flex-wrap items-center justify-between gap-3 pt-[4px] w-full">
              <button
                type="button"
                onclick={() => (chatOpen = true)}
                class="font-medium text-[12px] leading-[16px] text-[#047857] hover:text-[#065f46] hover:underline transition-colors cursor-pointer"
              >
                💡 Travou? Abrir chat do Agente Guia
              </button>

              <div class="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onclick={() => handleRunPipeline(1)}
                  disabled={submitting !== null}
                  title="Executar Pipeline 1: Resolvedor Simbólico (W) → Avaliador LLM"
                  class="bg-[#f1f5f9] hover:bg-[#e2e8f0] disabled:opacity-50 border border-[#cbd5e1] px-3 py-2.5 rounded-[12px] font-semibold text-[12px] leading-[16px] text-[#334155] transition-colors cursor-pointer"
                >
                  {submitting === 'p1' ? 'Executando...' : 'W → LLM'}
                </button>

                <button
                  type="button"
                  onclick={() => handleRunPipeline(2)}
                  disabled={submitting !== null}
                  title="Executar Pipeline 2: Resolvedor LLM → Avaliador Simbólico (W)"
                  class="bg-[#f1f5f9] hover:bg-[#e2e8f0] disabled:opacity-50 border border-[#cbd5e1] px-3 py-2.5 rounded-[12px] font-semibold text-[12px] leading-[16px] text-[#334155] transition-colors cursor-pointer"
                >
                  {submitting === 'p2' ? 'Executando...' : 'LLM → W'}
                </button>

                <button
                  type="button"
                  onclick={handleEvaluateSolution}
                  disabled={submitting !== null}
                  class="bg-[#2563eb] hover:bg-[#1d4ed8] disabled:opacity-60 shadow-[0px_1px_1px_rgba(0,0,0,0.05)] inline-flex items-center gap-[8px] px-[20px] py-[10px] rounded-[12px] font-semibold text-[14px] leading-[20px] text-white transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563eb] focus-visible:ring-offset-2"
                >
                  <span>
                    {submitting === 'sti' ? 'Avaliando...' : 'Enviar Solução para o STI'}
                  </span>
                  <span aria-hidden="true">→</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- Resultado da Avaliação / Pipelines (estilo claro Figma) -->
      <TutorResultsPanel {feedback} onClear={() => (feedback = null)} />
    </div>
  </main>

  <!-- Chat Flutuante do Agente Guia (Telas 02 e 03) -->
  <GuideChatWidget bind:open={chatOpen} problem={guideContext} />

  <!-- Modais de Banco de Problemas e Criação Manual (estilo claro Figma) -->
  <ProblemBankModal
    open={bankModalOpen}
    problems={bankProblems}
    loading={bankLoading}
    error={bankError}
    selectedId={currentChallenge.id}
    onSelect={handleSelectFromBank}
    onRefresh={() => loadProblemsFromBank(true)}
    onClose={() => (bankModalOpen = false)}
  />

  <ManualProblemModal
    open={manualModalOpen}
    onApply={handleApplyManualProblem}
    onClose={() => (manualModalOpen = false)}
  />
</div>

<style>
  .tutor-env {
    font-family: 'Inter', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  }
</style>
