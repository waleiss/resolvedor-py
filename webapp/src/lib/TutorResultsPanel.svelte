<script lang="ts">
import type { MediatorRoutingInfo } from './api';

interface EvaluationFeedback {
  kind: 'evaluation';
  log: string[];
  detectedMode?: 'syntactic' | 'semantic';
  semanticMethod?: 'truth_table' | 'refutation' | null;
  mediatorRouting?: MediatorRoutingInfo;
}

interface PipelineFeedback {
  kind: 'pipeline';
  pipeline: 1 | 2;
  data: any;
}

export type TutorFeedback = EvaluationFeedback | PipelineFeedback;

interface Props {
  feedback: TutorFeedback | null;
  onClear: () => void;
}

let { feedback, onClear }: Props = $props();

function isLineError(line: string): boolean {
  const lower = line.toLowerCase();
  return (
    lower.includes('inválid') ||
    lower.includes('erro') ||
    lower.includes('incorreto') ||
    lower.includes('incompleta') ||
    lower.includes('não alcançada') ||
    lower.includes('contém erros')
  );
}

function isLineSuccess(line: string): boolean {
  const lower = line.toLowerCase();
  return (
    lower.includes('válida') ||
    lower.includes('válido') ||
    lower.includes('correto') ||
    lower.includes('conclusão alcançada') ||
    lower.includes('sucesso')
  );
}

function formatDetectedModeBadge(fb: EvaluationFeedback): string | null {
  if (!fb.detectedMode) return null;
  if (fb.detectedMode === 'semantic') {
    const methodLabel = fb.semanticMethod === 'refutation' ? 'Refutação' : 'Tabela-Verdade';
    return `Mediador → Semântico • ${methodLabel} (Σ ⊨ α)`;
  }
  return 'Mediador → Sintático • Dedução Natural (Σ ⊢ α)';
}
</script>

{#if feedback}
  <section
    aria-label="Retorno do Agente Tutor"
    class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_2px_0px_rgba(0,0,0,0.05)] overflow-hidden w-full"
  >
    <div class="bg-[#f8fafc] border-b border-[#e2e8f0] px-5 py-3 flex items-center justify-between gap-3">
      <div class="flex flex-wrap items-center gap-2">
        <span class="size-2 rounded-full bg-[#2563eb]" aria-hidden="true"></span>
        <h2 class="font-semibold text-[14px] leading-[20px] text-[#0f172a]">
          {#if feedback.kind === 'evaluation'}
            Avaliação do Agente Tutor (STI)
          {:else}
            Resultado {feedback.pipeline === 1 ? 'Pipeline 1 (W → LLM)' : 'Pipeline 2 (LLM → W)'}
          {/if}
        </h2>
        {#if feedback.kind === 'evaluation' && formatDetectedModeBadge(feedback)}
          <span
            class="px-2.5 py-0.5 rounded-full text-[11px] font-semibold border {feedback.detectedMode === 'semantic'
              ? 'bg-[#ecfdf5] text-[#047857] border-[#a7f3d0]'
              : 'bg-[#eff6ff] text-[#1d4ed8] border-[#bfdbfe]'}"
          >
            {formatDetectedModeBadge(feedback)}
          </span>
        {/if}
      </div>

      <button
        type="button"
        onclick={onClear}
        class="text-[12px] font-medium text-[#64748b] hover:text-[#0f172a] transition-colors cursor-pointer"
      >
        Limpar
      </button>
    </div>

    <div class="p-5 space-y-4">
      {#if feedback.kind === 'evaluation'}
        {#if feedback.log.length === 0}
          <p class="text-[13px] text-[#64748b]">
            Nenhum passo foi reconhecido. Verifique o formato: <code class="font-mono text-[#1e293b]">(3) | q | Modus Ponens | 1, 2</code>.
          </p>
        {:else}
          <ul class="space-y-2">
            {#each feedback.log as line}
              <li
                class="rounded-[10px] border px-3.5 py-2.5 font-mono text-[13px] leading-[20px] whitespace-pre-wrap {isLineError(line)
                  ? 'bg-[#fef2f2] border-[#fecaca] text-[#991b1b]'
                  : isLineSuccess(line)
                    ? 'bg-[#ecfdf5] border-[#a7f3d0] text-[#065f46]'
                    : 'bg-[#f8fafc] border-[#e2e8f0] text-[#334155]'}"
              >
                {line}
              </li>
            {/each}
          </ul>
        {/if}
      {:else}
        {@const experiment = feedback.data?.experiment}
        {#if experiment}
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div class="bg-[#f8fafc] border border-[#e2e8f0] rounded-[12px] p-4 space-y-2.5">
              <div class="flex items-center justify-between gap-2">
                <h3 class="font-semibold text-[13px] text-[#0f172a]">
                  {experiment.solver?.type === 'llm' ? 'Solução do LLM' : 'Resolvedor Simbólico (W)'}
                </h3>
                <span class="text-[11px] font-medium px-2 py-0.5 rounded-full bg-[#eff6ff] text-[#1d4ed8] border border-[#bfdbfe]">
                  {experiment.solver?.model ?? 'Agente'}
                </span>
              </div>

              <div class="bg-[#0f172a] rounded-[8px] p-3 font-mono text-[12px] leading-[19px] text-[#f1f5f9] max-h-64 overflow-y-auto space-y-1">
                {#each experiment.solver_output?.steps_raw ?? [] as step}
                  <div>{step}</div>
                {/each}
              </div>
            </div>

            <div class="bg-[#f8fafc] border border-[#e2e8f0] rounded-[12px] p-4 space-y-2.5">
              <div class="flex items-center justify-between gap-2">
                <h3 class="font-semibold text-[13px] text-[#0f172a]">
                  {experiment.evaluator?.type === 'llm' ? 'Avaliação do LLM' : 'Avaliador Simbólico (W)'}
                </h3>
                <span class="text-[11px] font-medium px-2 py-0.5 rounded-full bg-[#ecfdf5] text-[#047857] border border-[#a7f3d0]">
                  {experiment.evaluator?.model ?? 'Avaliador'}
                </span>
              </div>

              <div class="bg-[#0f172a] rounded-[8px] p-3 font-mono text-[12px] leading-[19px] text-[#f1f5f9] max-h-64 overflow-y-auto space-y-1">
                {#if experiment.evaluation_output?.error}
                  <div class="text-[#fca5a5]">{experiment.evaluation_output.error}</div>
                {/if}
                {#each experiment.evaluation_output?.log ?? [] as line}
                  <div class="whitespace-pre-wrap">{line}</div>
                {/each}
              </div>
            </div>
          </div>
        {:else}
          <pre class="bg-[#0f172a] text-[#f1f5f9] rounded-[10px] p-4 text-[12px] overflow-x-auto">{JSON.stringify(feedback.data, null, 2)}</pre>
        {/if}

        {#if feedback.data?.saved_to}
          <div class="bg-[#eff6ff] border border-[#bfdbfe] rounded-[10px] px-3.5 py-2 text-[12px] text-[#1d4ed8]">
            Experimento salvo em: <code class="font-mono">{feedback.data.saved_to}</code>
          </div>
        {/if}
      {/if}
    </div>
  </section>
{/if}
