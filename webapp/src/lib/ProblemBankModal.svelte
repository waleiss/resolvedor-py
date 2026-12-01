<script lang="ts">
import type { SavedProblem } from '../types';

interface Props {
  open: boolean;
  problems: SavedProblem[];
  loading: boolean;
  error: string | null;
  selectedId: string | null;
  onSelect: (problem: SavedProblem, index: number) => void;
  onRefresh: () => void;
  onClose: () => void;
}

let { open, problems, loading, error, selectedId, onSelect, onRefresh, onClose }: Props = $props();

let difficultyFilter = $state<'all' | 'easy' | 'medium' | 'hard'>('all');
let searchQuery = $state('');

const filteredProblems = $derived(
  problems
    .map((problem, index) => ({ problem, index }))
    .filter(({ problem }) => {
      if (difficultyFilter !== 'all' && problem.difficulty.toLowerCase() !== difficultyFilter) {
        return false;
      }
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const inDesc = problem.description.toLowerCase().includes(q);
        const inConclusion = problem.conclusion.toLowerCase().includes(q);
        const inSentences = problem.sentences.some((s) => s.toLowerCase().includes(q));
        return inDesc || inConclusion || inSentences;
      }
      return true;
    })
);

function formatDifficulty(difficulty: string): { label: string; classes: string } {
  const key = difficulty.toLowerCase();
  if (key === 'easy') {
    return { label: 'Fácil', classes: 'bg-[#ecfdf5] text-[#047857] border-[#a7f3d0]' };
  }
  if (key === 'hard') {
    return { label: 'Difícil', classes: 'bg-[#fef2f2] text-[#b91c1c] border-[#fecaca]' };
  }
  return { label: 'Médio', classes: 'bg-[#fffbeb] text-[#b45309] border-[#fde68a]' };
}

function handleKeydown(event: KeyboardEvent) {
  if (open && event.key === 'Escape') {
    onClose();
  }
}
</script>

<svelte:window onkeydown={handleKeydown} />

{#if open}
  <div
    class="fixed inset-0 z-50 bg-[#0f172a]/40 backdrop-blur-[2px] flex items-center justify-center p-4"
    role="dialog"
    aria-modal="true"
    aria-labelledby="bank-modal-title"
  >
    <button
      type="button"
      aria-label="Fechar modal"
      class="fixed inset-0 cursor-default"
      onclick={onClose}
    ></button>

    <div
      class="relative z-10 w-full max-w-[820px] max-h-[85vh] bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_25px_50px_-12px_rgba(0,0,0,0.25)] overflow-hidden flex flex-col"
    >
      <!-- Header -->
      <div class="bg-[#2563eb] px-6 py-4 flex items-center justify-between gap-3 shrink-0">
        <div>
          <h2 id="bank-modal-title" class="font-semibold text-[16px] leading-[22px] text-white">
            Banco de Problemas
          </h2>
          <p class="text-[12px] leading-[16px] text-[#dbeafe]">
            Escolha um desafio cadastrado para praticar com o Agente Tutor
          </p>
        </div>

        <div class="flex items-center gap-2">
          <button
            type="button"
            onclick={onRefresh}
            disabled={loading}
            class="bg-white/15 hover:bg-white/25 text-white text-[12px] font-medium px-3 py-1.5 rounded-[10px] transition-colors cursor-pointer disabled:opacity-50"
          >
            {loading ? 'Atualizando...' : 'Recarregar'}
          </button>
          <button
            type="button"
            onclick={onClose}
            aria-label="Fechar"
            class="size-8 rounded-full bg-white/15 hover:bg-white/25 text-white flex items-center justify-center transition-colors cursor-pointer"
          >
            ✕
          </button>
        </div>
      </div>

      <!-- Filters -->
      <div class="bg-[#f8fafc] border-b border-[#e2e8f0] px-6 py-3 flex flex-wrap items-center justify-between gap-3 shrink-0">
        <div class="flex flex-wrap items-center gap-1.5">
          {#each [
            { value: 'all', label: 'Todos' },
            { value: 'easy', label: 'Fácil' },
            { value: 'medium', label: 'Médio' },
            { value: 'hard', label: 'Difícil' }
          ] as filter}
            <button
              type="button"
              onclick={() => (difficultyFilter = filter.value as typeof difficultyFilter)}
              class="px-3 py-1 rounded-full text-[12px] font-medium border transition-colors cursor-pointer {difficultyFilter === filter.value
                ? 'bg-[#2563eb] text-white border-[#2563eb]'
                : 'bg-white text-[#475569] border-[#cbd5e1] hover:bg-[#f1f5f9]'}"
            >
              {filter.label}
            </button>
          {/each}
        </div>

        <input
          type="search"
          bind:value={searchQuery}
          placeholder="Buscar por fórmula ou título..."
          class="w-full sm:w-64 bg-white border border-[#cbd5e1] rounded-[10px] px-3 py-1.5 text-[12px] text-[#0f172a] placeholder:text-[#94a3b8] focus:outline-none focus:border-[#2563eb] focus:ring-2 focus:ring-[#2563eb]/20"
        />
      </div>

      <!-- Content -->
      <div class="flex-1 overflow-y-auto p-6 bg-[#f8fafc]/50">
        {#if error}
          <div class="bg-[#fef2f2] border border-[#fecaca] text-[#b91c1c] rounded-[12px] p-4 text-[13px] mb-4">
            {error}
          </div>
        {/if}

        {#if loading && problems.length === 0}
          <div class="py-12 text-center text-[14px] text-[#64748b]">
            Carregando problemas do servidor...
          </div>
        {:else if filteredProblems.length === 0}
          <div class="py-12 text-center text-[14px] text-[#64748b]">
            Nenhum problema encontrado com esses filtros.
          </div>
        {:else}
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {#each filteredProblems as { problem, index } (problem.id)}
              {@const badge = formatDifficulty(problem.difficulty)}
              {@const isSelected = problem.id === selectedId}
              <div
                class="bg-white border rounded-[14px] p-4 flex flex-col justify-between gap-3 transition-all {isSelected
                  ? 'border-[#2563eb] ring-2 ring-[#2563eb]/15'
                  : 'border-[#e2e8f0] hover:border-[#cbd5e1]'}"
              >
                <div class="space-y-2.5">
                  <div class="flex items-start justify-between gap-2">
                    <span class="text-[11px] font-semibold uppercase tracking-[0.5px] text-[#2563eb]">
                      Desafio #{index + 1}
                    </span>
                    <span class="text-[11px] font-medium px-2 py-0.5 rounded-full border {badge.classes}">
                      {badge.label}
                    </span>
                  </div>

                  <h3 class="font-semibold text-[14px] leading-[20px] text-[#0f172a]">
                    {problem.description}
                  </h3>

                  <div class="bg-[#0f172a] rounded-[8px] p-2.5 font-mono text-[12px] leading-[18px] text-[#f1f5f9] space-y-0.5">
                    {#each problem.sentences as sentence, i}
                      <div>
                        <span class="text-[#94a3b8]">({i + 1})</span> {sentence}
                      </div>
                    {/each}
                    <div class="pt-1 mt-1 border-t border-white/10 text-[#93c5fd]">
                      ∴ {problem.conclusion}
                    </div>
                  </div>
                </div>

                <button
                  type="button"
                  onclick={() => onSelect(problem, index)}
                  class="w-full py-2 px-3 rounded-[10px] text-[12px] font-semibold transition-colors cursor-pointer {isSelected
                    ? 'bg-[#eff6ff] text-[#1d4ed8] border border-[#bfdbfe]'
                    : 'bg-[#2563eb] hover:bg-[#1d4ed8] text-white'}"
                >
                  {isSelected ? 'Desafio selecionado' : 'Carregar no Agente Tutor →'}
                </button>
              </div>
            {/each}
          </div>
        {/if}
      </div>
    </div>
  </div>
{/if}
