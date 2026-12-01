<script lang="ts">
import { createProblem } from './api';
import type { SavedProblem } from '../types';

export interface CustomProblemInput {
  title: string;
  sentences: string[];
  conclusion: string;
  difficulty: string;
  savedProblem?: SavedProblem;
}

interface Props {
  open: boolean;
  onApply: (data: CustomProblemInput) => void;
  onClose: () => void;
}

let { open, onApply, onClose }: Props = $props();

const logicalSymbols = [
  { symbol: '¬', label: 'NOT' },
  { symbol: '∧', label: 'AND' },
  { symbol: '∨', label: 'OR' },
  { symbol: '→', label: 'IMP' },
  { symbol: '↔', label: 'BIIMP' },
  { symbol: '(', label: '(' },
  { symbol: ')', label: ')' }
];

let title = $state('');
let sentences = $state<string[]>(['', '']);
let conclusion = $state('');
let difficulty = $state<'easy' | 'medium' | 'hard'>('medium');
let saveToBank = $state(false);
let saving = $state(false);
let formError = $state<string | null>(null);
let lastFocusedInput = $state<HTMLInputElement | null>(null);

function addSentence() {
  sentences = [...sentences, ''];
}

function removeSentence(index: number) {
  if (sentences.length > 1) {
    sentences = sentences.filter((_, i) => i !== index);
  }
}

function insertSymbol(symbol: string) {
  const input = lastFocusedInput;
  if (!input) {
    formError = 'Clique em um campo de premissa ou conclusão antes de inserir o símbolo.';
    return;
  }

  formError = null;
  const start = input.selectionStart ?? input.value.length;
  const end = input.selectionEnd ?? input.value.length;
  const updated = input.value.slice(0, start) + symbol + input.value.slice(end);
  input.value = updated;
  input.dispatchEvent(new Event('input', { bubbles: true }));
  const pos = start + symbol.length;
  requestAnimationFrame(() => {
    input.focus();
    input.setSelectionRange(pos, pos);
  });
}

async function handleSubmit(event: SubmitEvent) {
  event.preventDefault();
  formError = null;

  const cleanedSentences = sentences.map((s) => s.trim()).filter(Boolean);
  const cleanedConclusion = conclusion.trim();

  if (cleanedSentences.length === 0) {
    formError = 'Adicione pelo menos uma premissa.';
    return;
  }
  if (!cleanedConclusion) {
    formError = 'Informe a conclusão do argumento.';
    return;
  }

  const finalTitle =
    title.trim() || `${cleanedSentences.join(', ')} ⊢ ${cleanedConclusion}`;

  let savedProblem: SavedProblem | undefined;

  if (saveToBank) {
    saving = true;
    try {
      const response = await createProblem({
        description: finalTitle,
        sentences: cleanedSentences,
        conclusion: cleanedConclusion,
        difficulty
      });
      if (response.problem) {
        savedProblem = response.problem;
      }
    } catch (err) {
      formError =
        err instanceof Error
          ? `Não foi possível salvar no banco (${err.message}). Você ainda pode usar o problema sem salvar.`
          : 'Erro ao salvar no banco de problemas.';
      saving = false;
      return;
    } finally {
      saving = false;
    }
  }

  onApply({
    title: finalTitle,
    sentences: cleanedSentences,
    conclusion: cleanedConclusion,
    difficulty,
    savedProblem
  });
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
    aria-labelledby="manual-problem-title"
  >
    <button
      type="button"
      aria-label="Fechar modal"
      class="fixed inset-0 cursor-default"
      onclick={onClose}
    ></button>

    <div
      class="relative z-10 w-full max-w-[640px] max-h-[88vh] bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_25px_50px_-12px_rgba(0,0,0,0.25)] overflow-hidden flex flex-col"
    >
      <!-- Header -->
      <div class="bg-[#2563eb] px-6 py-4 flex items-center justify-between gap-3 shrink-0">
        <div>
          <h2 id="manual-problem-title" class="font-semibold text-[16px] leading-[22px] text-white">
            Criar Problema Manual
          </h2>
          <p class="text-[12px] leading-[16px] text-[#dbeafe]">
            Monte suas próprias premissas e conclusão para testar no Agente Tutor
          </p>
        </div>

        <button
          type="button"
          onclick={onClose}
          aria-label="Fechar"
          class="size-8 rounded-full bg-white/15 hover:bg-white/25 text-white flex items-center justify-center transition-colors cursor-pointer"
        >
          ✕
        </button>
      </div>

      <form onsubmit={handleSubmit} class="flex-1 overflow-y-auto p-6 space-y-4">
        <!-- Barra de símbolos lógicos -->
        <div class="bg-[#f8fafc] border border-[#e2e8f0] rounded-[12px] p-3 flex flex-wrap items-center justify-between gap-2">
          <span class="text-[12px] font-medium text-[#475569]">Inserir símbolo lógico:</span>
          <div class="flex flex-wrap gap-1.5">
            {#each logicalSymbols as item}
              <button
                type="button"
                onclick={() => insertSymbol(item.symbol)}
                title={item.label}
                class="px-2.5 py-1 rounded-[8px] bg-white hover:bg-[#eff6ff] hover:text-[#1d4ed8] border border-[#cbd5e1] text-[13px] font-mono font-semibold text-[#1e293b] transition-colors cursor-pointer"
              >
                {item.symbol}
              </button>
            {/each}
          </div>
        </div>

        <!-- Título e dificuldade -->
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div class="sm:col-span-2">
            <label for="manual-title" class="block text-[13px] font-semibold text-[#1e293b] mb-1">
              Título / Descrição (opcional)
            </label>
            <input
              id="manual-title"
              type="text"
              bind:value={title}
              placeholder="Ex.: Dedução com Modus Ponens"
              class="w-full bg-white border border-[#cbd5e1] rounded-[10px] px-3 py-2 text-[13px] text-[#0f172a] placeholder:text-[#94a3b8] focus:outline-none focus:border-[#2563eb] focus:ring-2 focus:ring-[#2563eb]/20"
            />
          </div>
          <div>
            <label for="manual-difficulty" class="block text-[13px] font-semibold text-[#1e293b] mb-1">
              Dificuldade
            </label>
            <select
              id="manual-difficulty"
              bind:value={difficulty}
              class="w-full bg-white border border-[#cbd5e1] rounded-[10px] px-3 py-2 text-[13px] text-[#0f172a] focus:outline-none focus:border-[#2563eb] focus:ring-2 focus:ring-[#2563eb]/20"
            >
              <option value="easy">Fácil</option>
              <option value="medium">Médio</option>
              <option value="hard">Difícil</option>
            </select>
          </div>
        </div>

        <!-- Premissas -->
        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <span class="text-[13px] font-semibold text-[#1e293b]">Sentenças (premissas)</span>
            <button
              type="button"
              onclick={addSentence}
              class="text-[12px] font-semibold text-[#2563eb] hover:text-[#1d4ed8] cursor-pointer"
            >
              + Adicionar premissa
            </button>
          </div>

          {#each sentences as _, index}
            <div class="flex items-center gap-2">
              <div class="relative flex-1">
                <span class="absolute left-3 top-1/2 -translate-y-1/2 text-[12px] font-mono text-[#94a3b8]">
                  ({index + 1})
                </span>
                <input
                  type="text"
                  bind:value={sentences[index]}
                  onfocus={(e) => (lastFocusedInput = e.currentTarget)}
                  placeholder="Ex.: p → q"
                  class="w-full bg-white border border-[#cbd5e1] rounded-[10px] pl-10 pr-3 py-2 font-mono text-[13px] text-[#0f172a] placeholder:text-[#94a3b8] focus:outline-none focus:border-[#2563eb] focus:ring-2 focus:ring-[#2563eb]/20"
                />
              </div>
              {#if sentences.length > 1}
                <button
                  type="button"
                  onclick={() => removeSentence(index)}
                  aria-label={`Remover premissa ${index + 1}`}
                  class="size-9 rounded-[10px] bg-[#fef2f2] hover:bg-[#fee2e2] border border-[#fecaca] text-[#dc2626] flex items-center justify-center text-[13px] font-semibold transition-colors cursor-pointer shrink-0"
                >
                  ✕
                </button>
              {/if}
            </div>
          {/each}
        </div>

        <!-- Conclusão -->
        <div>
          <label for="manual-conclusion" class="block text-[13px] font-semibold text-[#1e293b] mb-1">
            Conclusão (∴)
          </label>
          <div class="relative">
            <span class="absolute left-3 top-1/2 -translate-y-1/2 text-[14px] font-mono font-bold text-[#2563eb]">
              ∴
            </span>
            <input
              id="manual-conclusion"
              type="text"
              bind:value={conclusion}
              onfocus={(e) => (lastFocusedInput = e.currentTarget)}
              placeholder="Ex.: q"
              class="w-full bg-white border border-[#cbd5e1] rounded-[10px] pl-9 pr-3 py-2 font-mono text-[13px] text-[#0f172a] placeholder:text-[#94a3b8] focus:outline-none focus:border-[#2563eb] focus:ring-2 focus:ring-[#2563eb]/20"
            />
          </div>
        </div>

        <!-- Salvar no banco -->
        <label class="flex items-center gap-2 text-[13px] text-[#475569] cursor-pointer select-none">
          <input
            type="checkbox"
            bind:checked={saveToBank}
            class="size-4 rounded border-[#cbd5e1] accent-[#2563eb]"
          />
          <span>Salvar também no Banco de Problemas (backend)</span>
        </label>

        {#if formError}
          <div class="bg-[#fef2f2] border border-[#fecaca] text-[#b91c1c] rounded-[10px] px-3.5 py-2.5 text-[12px]">
            {formError}
          </div>
        {/if}

        <div class="pt-2 flex items-center justify-end gap-2 border-t border-[#e2e8f0]">
          <button
            type="button"
            onclick={onClose}
            class="px-4 py-2 rounded-[10px] bg-[#f1f5f9] hover:bg-[#e2e8f0] text-[#334155] text-[13px] font-semibold transition-colors cursor-pointer"
          >
            Cancelar
          </button>
          <button
            type="submit"
            disabled={saving}
            class="px-5 py-2 rounded-[10px] bg-[#2563eb] hover:bg-[#1d4ed8] disabled:opacity-60 text-white text-[13px] font-semibold transition-colors cursor-pointer"
          >
            {saving ? 'Salvando...' : 'Carregar no Agente Tutor →'}
          </button>
        </div>
      </form>
    </div>
  </div>
{/if}
