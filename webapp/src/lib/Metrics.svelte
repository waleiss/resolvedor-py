<script lang="ts">
import { onMount } from 'svelte';
import { getExperimentsWithAnalysis, getProblems } from './api';
import { learningStore } from './learningStore';
import type { Experiment, SavedProblem } from '../types';
import TutorHeader from './TutorHeader.svelte';
import ExperimentsMetricsPanel from './ExperimentsMetricsPanel.svelte';
import kpiCheckIcon from '../assets/kpi-check-icon.svg';
import kpiErrorIcon from '../assets/kpi-error-icon.svg';
import kpiHintIcon from '../assets/kpi-hint-icon.svg';

interface DashboardProblemRow {
  id: string;
  title: string;
  topic: string;
  status: 'concluido' | 'pendente';
  errors: number;
  hints: number;
}

const FALLBACK_CATALOG: SavedProblem[] = [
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

let activeTab = $state<'learning' | 'experiments'>('learning');
let bankProblems = $state<SavedProblem[]>([]);
let experiments = $state<Experiment[]>([]);
let experimentsLoading = $state(true);
let experimentsError = $state('');

function formatDifficultyLabel(difficulty?: string): string {
  const key = (difficulty ?? 'medium').toLowerCase();
  if (key === 'easy') return 'Fácil';
  if (key === 'hard') return 'Difícil';
  return 'Médio';
}

const problemRows = $derived.by<DashboardProblemRow[]>(() => {
  const state = $learningStore;
  const catalog = bankProblems.length > 0 ? bankProblems : FALLBACK_CATALOG;
  const seen = new Set<string>();
  const rows: DashboardProblemRow[] = [];

  for (const problem of catalog) {
    seen.add(problem.id);
    const tracked = state.problems[problem.id];
    rows.push({
      id: problem.id,
      title: problem.description,
      topic: `Lógica Proposicional • ${formatDifficultyLabel(problem.difficulty)}`,
      status: tracked?.status ?? 'pendente',
      errors: tracked?.errors ?? 0,
      hints: tracked?.hints ?? 0
    });
  }

  for (const tracked of Object.values(state.problems)) {
    if (!seen.has(tracked.problemId)) {
      rows.unshift({
        id: tracked.problemId,
        title: tracked.title,
        topic: tracked.topic,
        status: tracked.status,
        errors: tracked.errors,
        hints: tracked.hints
      });
    }
  }

  return rows;
});

const totalSuccesses = $derived(
  Object.values($learningStore.problems).reduce((sum, item) => sum + item.successes, 0)
);

const totalErrors = $derived(
  Object.values($learningStore.problems).reduce((sum, item) => sum + item.errors, 0)
);

const totalHints = $derived(
  Object.values($learningStore.problems).reduce((sum, item) => sum + item.hints, 0)
);

const interactionEvents = $derived($learningStore.events);

async function loadExperiments() {
  experimentsLoading = true;
  experimentsError = '';
  try {
    experiments = await getExperimentsWithAnalysis();
  } catch (err) {
    experimentsError = err instanceof Error ? err.message : 'Erro ao carregar experimentos';
  } finally {
    experimentsLoading = false;
  }
}

async function loadProblemsCatalog() {
  try {
    bankProblems = await getProblems();
  } catch {
    // Fallback catalog keeps Dashboard functional when backend is offline
  }
}

onMount(() => {
  learningStore.syncFromServer();
  loadProblemsCatalog();
  loadExperiments();
});
</script>

<div class="tutor-dashboard flex-1 w-full flex flex-col bg-[#f8fafc] text-[#0f172a]">
  <TutorHeader />

  <main class="flex-1 flex flex-col items-center px-4 sm:px-8 py-[24px] pb-12">
    <div class="w-full max-w-[896px] flex flex-col gap-[24px]">
      <!-- Cabeçalho Dashboard (Tela 04 Figma) -->
      <section
        aria-label="Cabeçalho do Dashboard"
        class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_1px_rgba(0,0,0,0.05)] p-[24px] flex items-center gap-4 w-full"
      >
        <div class="flex items-center gap-[12px] min-w-0">
          <div
            class="bg-[#fef3c7] rounded-[16px] size-[48px] flex items-center justify-center shrink-0"
            aria-hidden="true"
          >
            <span class="text-[24px] leading-[32px] text-[#d97706]">📊</span>
          </div>

          <div class="min-w-0">
            <h1 class="font-bold text-[24px] leading-[32px] text-[#0f172a]">
              Dashboard de Aprendizagem
            </h1>
            <p class="font-normal text-[14px] leading-[20px] text-[#64748b]">
              Métricas atualizadas em tempo real conforme suas interações com os agentes
            </p>
          </div>
        </div>
      </section>

      <!-- Abas: Aprendizagem (Tela 04) + Experimentos (Agente W × Gemini) -->
      <div class="flex flex-wrap items-center justify-between gap-3 w-full">
        <div
          role="tablist"
          aria-label="Visões do Dashboard"
          class="inline-flex flex-wrap items-center p-1 rounded-[12px] bg-white border border-[#e2e8f0] shadow-[0px_1px_1px_rgba(0,0,0,0.04)] gap-1"
        >
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'learning'}
            onclick={() => (activeTab = 'learning')}
            class="px-4 py-2 rounded-[9px] text-[13px] font-semibold transition-colors cursor-pointer {activeTab === 'learning'
              ? 'bg-[#2563eb] text-white shadow-[0_1px_2px_rgba(37,99,235,0.25)]'
              : 'text-[#475569] hover:text-[#0f172a] hover:bg-[#f8fafc]'}"
          >
            Aprendizagem (Tempo Real)
          </button>

          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'experiments'}
            onclick={() => (activeTab = 'experiments')}
            class="inline-flex items-center gap-2 px-4 py-2 rounded-[9px] text-[13px] font-semibold transition-colors cursor-pointer {activeTab === 'experiments'
              ? 'bg-[#2563eb] text-white shadow-[0_1px_2px_rgba(37,99,235,0.25)]'
              : 'text-[#475569] hover:text-[#0f172a] hover:bg-[#f8fafc]'}"
          >
            <span>Experimentos (Agente W × Gemini)</span>
            {#if experiments.length > 0}
              <span
                class="px-1.5 py-0.5 rounded-full text-[11px] font-semibold {activeTab === 'experiments'
                  ? 'bg-white/20 text-white'
                  : 'bg-[#f1f5f9] text-[#475569]'}"
              >
                {experiments.length}
              </span>
            {/if}
          </button>
        </div>

        {#if activeTab === 'learning' && interactionEvents.length > 0}
          <button
            type="button"
            onclick={() => learningStore.clear()}
            class="text-[12px] font-medium text-[#64748b] hover:text-[#e11d48] transition-colors cursor-pointer"
          >
            Limpar histórico
          </button>
        {/if}
      </div>

      {#if activeTab === 'learning'}
        <!-- 3 Cards KPIs (Tela 04 Figma) -->
        <section aria-label="Indicadores de desempenho" class="grid grid-cols-1 sm:grid-cols-3 gap-[16px] w-full">
          <!-- Acertos -->
          <div
            class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_1px_rgba(0,0,0,0.05)] p-[24px] flex items-center justify-between gap-3"
          >
            <div class="flex flex-col gap-[4px]">
              <span
                class="font-semibold text-[12px] leading-[16px] tracking-[0.6px] uppercase text-[#94a3b8]"
              >
                Acertos (Tutor)
              </span>
              <span class="font-bold text-[30px] leading-[36px] text-[#059669] pt-[2px]">
                {totalSuccesses}
              </span>
              <span class="font-normal text-[12px] leading-[16px] text-[#64748b]">
                Problemas resolvidos
              </span>
            </div>

            <div
              class="bg-[#ecfdf5] rounded-[12px] size-[48px] flex items-center justify-center shrink-0"
              aria-hidden="true"
            >
              <img
                src={kpiCheckIcon}
                alt=""
                width="24"
                height="24"
                class="block w-[24px] h-[24px] shrink-0"
              />
            </div>
          </div>

          <!-- Erros -->
          <div
            class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_1px_rgba(0,0,0,0.05)] p-[24px] flex items-center justify-between gap-3"
          >
            <div class="flex flex-col gap-[4px]">
              <span
                class="font-semibold text-[12px] leading-[16px] tracking-[0.6px] uppercase text-[#94a3b8]"
              >
                Erros (Tutor)
              </span>
              <span class="font-bold text-[30px] leading-[36px] text-[#e11d48] pt-[2px]">
                {totalErrors}
              </span>
              <span class="font-normal text-[12px] leading-[16px] text-[#64748b]">
                Tentativas incorretas
              </span>
            </div>

            <div
              class="bg-[#fff1f2] rounded-[12px] size-[48px] flex items-center justify-center shrink-0"
              aria-hidden="true"
            >
              <img
                src={kpiErrorIcon}
                alt=""
                width="24"
                height="24"
                class="block w-[24px] h-[24px] shrink-0"
              />
            </div>
          </div>

          <!-- Dicas -->
          <div
            class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_1px_rgba(0,0,0,0.05)] p-[24px] flex items-center justify-between gap-3"
          >
            <div class="flex flex-col gap-[4px]">
              <span
                class="font-semibold text-[12px] leading-[16px] tracking-[0.6px] uppercase text-[#94a3b8]"
              >
                Dicas Pedidas (Guia)
              </span>
              <span class="font-bold text-[30px] leading-[36px] text-[#2563eb] pt-[2px]">
                {totalHints}
              </span>
              <span class="font-normal text-[12px] leading-[16px] text-[#64748b]">
                Pistas solicitadas no chat
              </span>
            </div>

            <div
              class="bg-[#eff6ff] rounded-[12px] size-[48px] flex items-center justify-center shrink-0"
              aria-hidden="true"
            >
              <img
                src={kpiHintIcon}
                alt=""
                width="24"
                height="24"
                class="block w-[24px] h-[24px] shrink-0"
              />
            </div>
          </div>
        </section>

        <!-- Tabela + Histórico (12 colunas, 7 + 5 — Tela 04 Figma) -->
        <section class="grid grid-cols-1 lg:grid-cols-12 gap-[24px] items-start w-full">
          <!-- Desempenho por Problema (7 cols) -->
          <div
            class="lg:col-span-7 bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_2px_0px_rgba(0,0,0,0.05)] overflow-hidden"
          >
            <div class="bg-[#f8fafc]/70 border-b border-[#e2e8f0] px-[20px] py-[16px]">
              <h2 class="font-bold text-[16px] leading-[24px] text-[#1e293b]">
                Desempenho por Problema
              </h2>
            </div>

            <div class="overflow-x-auto">
              <table class="w-full text-left border-collapse">
                <thead>
                  <tr class="bg-[#f8fafc]/40 border-b border-[#e2e8f0]">
                    <th class="px-[16px] py-[12px] font-semibold text-[12px] leading-[16px] uppercase text-[#94a3b8]">
                      Problema
                    </th>
                    <th class="px-[16px] py-[12px] font-semibold text-[12px] leading-[16px] uppercase text-[#94a3b8]">
                      Status
                    </th>
                    <th class="px-[16px] py-[12px] font-semibold text-[12px] leading-[16px] uppercase text-[#94a3b8] text-center">
                      Erros
                    </th>
                    <th class="px-[16px] py-[12px] font-semibold text-[12px] leading-[16px] uppercase text-[#94a3b8] text-center">
                      Dicas
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {#each problemRows as row, idx (row.id)}
                    <tr class={idx > 0 ? 'border-t border-[#f1f5f9]' : ''}>
                      <td class="px-[16px] py-[12px]">
                        <div class="font-medium text-[14px] leading-[20px] text-[#1e293b]">
                          {row.title}
                        </div>
                        <div class="font-normal text-[12px] leading-[16px] text-[#94a3b8]">
                          {row.topic}
                        </div>
                      </td>
                      <td class="px-[16px] py-[12px] align-middle">
                        {#if row.status === 'concluido'}
                          <span
                            class="inline-flex items-center bg-[#d1fae5] px-[10px] py-[2px] rounded-full font-medium text-[12px] leading-[16px] text-[#047857] whitespace-nowrap"
                          >
                            Concluído
                          </span>
                        {:else}
                          <span
                            class="inline-flex items-center bg-[#f1f5f9] px-[10px] py-[2px] rounded-full font-medium text-[12px] leading-[16px] text-[#475569] whitespace-nowrap"
                          >
                            Pendente
                          </span>
                        {/if}
                      </td>
                      <td class="px-[16px] py-[12px] align-middle text-center font-semibold text-[14px] leading-[20px] text-[#e11d48]">
                        {row.errors}
                      </td>
                      <td class="px-[16px] py-[12px] align-middle text-center font-semibold text-[14px] leading-[20px] text-[#2563eb]">
                        {row.hints}
                      </td>
                    </tr>
                  {/each}
                </tbody>
              </table>
            </div>
          </div>

          <!-- Histórico de Interações (5 cols) -->
          <div
            class="lg:col-span-5 bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_1px_rgba(0,0,0,0.05)] overflow-hidden"
          >
            <div
              class="bg-[#f8fafc]/70 border-b border-[#e2e8f0] px-[20px] py-[16px] flex items-center justify-between gap-2"
            >
              <h2 class="font-bold text-[16px] leading-[24px] text-[#1e293b]">
                Histórico de Interações
              </h2>
              <span class="font-normal text-[12px] leading-[16px] text-[#94a3b8]">
                Tempo real
              </span>
            </div>

            <div class="p-[16px] flex flex-col gap-[10px] max-h-[380px] overflow-y-auto">
              {#if interactionEvents.length === 0}
                <div class="py-8 px-3 text-center space-y-2">
                  <p class="text-[13px] font-medium text-[#475569]">
                    Nenhuma interação registrada ainda.
                  </p>
                  <p class="text-[12px] leading-[18px] text-[#94a3b8]">
                    Resolva um desafio no Agente Tutor ou peça uma dica ao Agente Guia para acompanhar seu histórico aqui em tempo real.
                  </p>
                  <a
                    href="#/pratica"
                    class="inline-flex items-center mt-2 text-[12px] font-semibold text-[#2563eb] hover:text-[#1d4ed8]"
                  >
                    Ir para o ambiente de prática →
                  </a>
                </div>
              {:else}
                {#each interactionEvents as event (event.id)}
                  <div
                    class="bg-[#f8fafc] border border-[#e2e8f0]/70 rounded-[12px] p-[10px] flex items-start justify-between gap-2 w-full"
                  >
                    <div class="flex items-start gap-[8px] min-w-0">
                      {#if event.type === 'acerto'}
                        <span
                          class="bg-[#d1fae5] px-[8px] py-[2px] rounded-[4px] font-semibold text-[11px] leading-[16px] text-[#047857] shrink-0"
                        >
                          Acerto
                        </span>
                      {:else if event.type === 'dica'}
                        <span
                          class="bg-[#dbeafe] px-[8px] py-[2px] rounded-[4px] font-semibold text-[11px] leading-[16px] text-[#1d4ed8] shrink-0"
                        >
                          Dica
                        </span>
                      {:else}
                        <span
                          class="bg-[#ffe4e6] px-[8px] py-[2px] rounded-[4px] font-semibold text-[11px] leading-[16px] text-[#be123c] shrink-0"
                        >
                          Erro
                        </span>
                      {/if}

                      <span class="font-normal text-[12px] leading-[16px] text-[#334155] break-words">
                        {event.description}
                      </span>
                    </div>

                    <span class="font-normal text-[11px] leading-[16px] text-[#94a3b8] shrink-0">
                      {event.time}
                    </span>
                  </div>
                {/each}
              {/if}
            </div>
          </div>
        </section>
      {:else}
        <ExperimentsMetricsPanel
          {experiments}
          loading={experimentsLoading}
          error={experimentsError}
          onReload={loadExperiments}
        />
      {/if}
    </div>
  </main>
</div>

<style>
  .tutor-dashboard {
    font-family: 'Inter', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  }
</style>
