<script lang="ts">
import type { Experiment, AnalysisErrorType } from '../types';

type TeamKey = 'agent_w' | 'gemini';
type DifficultyKey = 'easy' | 'medium' | 'hard' | 'unknown';
type StructureKey =
  | 'Muitos Modus Ponens'
  | 'Muitas negações'
  | 'De Morgan'
  | 'Disjunção'
  | 'Mista / Outros';

interface BucketStats {
  total: number;
  analyzed: number;
  success: number;
  fullyCorrect: number;
  conclusionCorrect: number;
  validRatioSum: number;
  stepsSum: number;
}

interface TeamStats extends BucketStats {
  difficulties: Record<string, BucketStats>;
  structures: Record<string, BucketStats>;
  errors: Record<string, number>;
}

interface MetricsState {
  agent_w: TeamStats;
  gemini: TeamStats;
}

interface Props {
  experiments: Experiment[];
  loading: boolean;
  error: string;
  onReload: () => void;
}

let { experiments, loading, error, onReload }: Props = $props();

const overallRows = [
  { key: 'success', label: 'Taxa de sucesso' },
  { key: 'fullyCorrect', label: 'Taxa de correção completa' },
  { key: 'conclusionCorrect', label: 'Taxa de conclusão correta' },
  { key: 'validSteps', label: 'Percentual de passos válidos' },
  { key: 'avgSteps', label: 'Número médio de passos' }
] as const;

const difficultyRows: DifficultyKey[] = ['easy', 'medium', 'hard'];
const difficultyLabels: Record<DifficultyKey, string> = {
  easy: 'Fácil',
  medium: 'Médio',
  hard: 'Difícil',
  unknown: 'Sem classificação'
};

const structureRows: StructureKey[] = [
  'Muitos Modus Ponens',
  'Muitas negações',
  'De Morgan',
  'Disjunção',
  'Mista / Outros'
];

const errorRows: AnalysisErrorType[] = [
  'aplicação inválida de regra',
  'regra inexistente',
  'conclusão não alcançada',
  'uso incorreto de referência a linhas anteriores'
];

function createEmptyBucket(): BucketStats {
  return {
    total: 0,
    analyzed: 0,
    success: 0,
    fullyCorrect: 0,
    conclusionCorrect: 0,
    validRatioSum: 0,
    stepsSum: 0
  };
}

function createEmptyTeamStats(): TeamStats {
  return {
    ...createEmptyBucket(),
    difficulties: {},
    structures: {},
    errors: {}
  };
}

function getTeamKey(experiment: Experiment): TeamKey {
  return experiment.solver?.type === 'llm' ? 'gemini' : 'agent_w';
}

function normalizeDifficulty(value?: string): DifficultyKey {
  const normalized = value?.toLowerCase?.() ?? '';
  if (normalized === 'easy' || normalized === 'medium' || normalized === 'hard') {
    return normalized;
  }
  return 'unknown';
}

function getStructureKey(experiment: Experiment): StructureKey {
  const text = [
    experiment.problem?.description ?? '',
    ...(experiment.problem?.sentences ?? []),
    experiment.problem?.conclusion ?? ''
  ].join(' ');

  const implicationCount = (text.match(/→/g) ?? []).length;
  const negationCount = (text.match(/¬/g) ?? []).length;
  const disjunctionCount = (text.match(/∨/g) ?? []).length;
  const conjunctionCount = (text.match(/∧/g) ?? []).length;

  const hasDeMorganPattern =
    /¬\s*\([^)]*[∧∨][^)]*\)/.test(text) ||
    (negationCount >= 1 && conjunctionCount + disjunctionCount >= 1);

  if (hasDeMorganPattern) return 'De Morgan';
  if (negationCount >= 3) return 'Muitas negações';
  if (disjunctionCount >= 2) return 'Disjunção';
  if (implicationCount >= 2) return 'Muitos Modus Ponens';
  return 'Mista / Outros';
}

function ensureBucket(container: Record<string, BucketStats>, key: string): BucketStats {
  if (!container[key]) {
    container[key] = createEmptyBucket();
  }
  return container[key];
}

function accumulateBucket(bucket: BucketStats, experiment: Experiment) {
  bucket.total += 1;
  if (experiment.solver_output?.success) {
    bucket.success += 1;
  }
  if (!experiment.analysis) return;

  bucket.analyzed += 1;
  if (experiment.analysis.is_fully_correct) bucket.fullyCorrect += 1;
  if (experiment.analysis.reaches_target_conclusion) bucket.conclusionCorrect += 1;

  const steps = experiment.analysis.num_steps;
  const validSteps = experiment.analysis.num_valid_steps;
  if (steps > 0) {
    bucket.validRatioSum += validSteps / steps;
  }
  bucket.stepsSum += steps;
}

const metrics = $derived.by<MetricsState>(() => {
  const state: MetricsState = {
    agent_w: createEmptyTeamStats(),
    gemini: createEmptyTeamStats()
  };

  for (const experiment of experiments) {
    const team = state[getTeamKey(experiment)];
    accumulateBucket(team, experiment);

    const diffBucket = ensureBucket(
      team.difficulties,
      normalizeDifficulty(experiment.problem?.difficulty)
    );
    accumulateBucket(diffBucket, experiment);

    const structBucket = ensureBucket(team.structures, getStructureKey(experiment));
    accumulateBucket(structBucket, experiment);

    if (experiment.analysis?.error_type) {
      const errorKey = experiment.analysis.error_type;
      team.errors[errorKey] = (team.errors[errorKey] ?? 0) + 1;
    }
  }

  return state;
});

function formatPercent(value: number, total: number): string {
  if (!total) return '—';
  return `${((value / total) * 100).toFixed(1)}%`;
}

function formatAverage(value: number, total: number): string {
  if (!total) return '—';
  return (value / total).toFixed(2);
}

function getMetricValue(stats: TeamStats, metric: string): string {
  switch (metric) {
    case 'success':
      return formatPercent(stats.success, stats.total);
    case 'fullyCorrect':
      return formatPercent(stats.fullyCorrect, stats.analyzed);
    case 'conclusionCorrect':
      return formatPercent(stats.conclusionCorrect, stats.analyzed);
    case 'validSteps':
      return formatPercent(stats.validRatioSum, stats.analyzed);
    case 'avgSteps':
      return formatAverage(stats.stepsSum, stats.analyzed);
    default:
      return '—';
  }
}

function getBucket(
  stats: TeamStats,
  category: string,
  bucketMap: 'difficulties' | 'structures'
): BucketStats {
  return stats[bucketMap][category] ?? createEmptyBucket();
}

function getBucketLines(bucket: BucketStats): string[] {
  return [
    `Sucesso: ${formatPercent(bucket.success, bucket.total)}`,
    `Correção: ${formatPercent(bucket.fullyCorrect, bucket.analyzed)}`,
    `Conclusão: ${formatPercent(bucket.conclusionCorrect, bucket.analyzed)}`,
    `Passos válidos: ${formatPercent(bucket.validRatioSum, bucket.analyzed)}`,
    `Média de passos: ${formatAverage(bucket.stepsSum, bucket.analyzed)}`
  ];
}

function formatErrorCell(stats: TeamStats, errorType: AnalysisErrorType): string {
  const totalErrors = Object.values(stats.errors).reduce((sum, val) => sum + val, 0);
  const count = stats.errors[errorType] ?? 0;
  if (!totalErrors) return '—';
  return `${count} (${formatPercent(count, totalErrors)})`;
}
</script>

<div class="space-y-6 w-full">
  <!-- Barra de contexto + Recarregar -->
  <div class="flex flex-wrap items-center justify-between gap-3">
    <p class="text-[13px] leading-[18px] text-[#64748b]">
      Comparativo quantitativo entre <strong class="text-[#1e293b]">Agente W</strong> e
      <strong class="text-[#1e293b]">Gemini</strong> a partir dos experimentos salvos no servidor.
    </p>

    <button
      type="button"
      onclick={onReload}
      disabled={loading}
      class="inline-flex items-center gap-1.5 bg-white hover:bg-[#eff6ff] disabled:opacity-60 border border-[#cbd5e1] hover:border-[#bfdbfe] rounded-[10px] px-3.5 py-1.5 text-[12px] font-semibold text-[#1e293b] hover:text-[#1d4ed8] transition-colors cursor-pointer"
    >
      <span>{loading ? 'Atualizando...' : '↻ Recarregar métricas'}</span>
    </button>
  </div>

  {#if error}
    <div
      role="alert"
      class="bg-[#fef2f2] border border-[#fecaca] rounded-[12px] px-4 py-3 text-[13px] text-[#b91c1c]"
    >
      Não foi possível carregar os experimentos do backend: {error}
    </div>
  {/if}

  {#if loading && experiments.length === 0}
    <div
      class="bg-white border border-[#e2e8f0] rounded-[16px] p-12 text-center text-[14px] text-[#64748b]"
    >
      Carregando métricas dos experimentos...
    </div>
  {:else}
    {@const agentStats = metrics.agent_w}
    {@const geminiStats = metrics.gemini}

    <!-- Cards comparativos gerais -->
    <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
      <div
        class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_2px_rgba(0,0,0,0.05)] overflow-hidden"
      >
        <div
          class="bg-[#f8fafc]/70 border-b border-[#e2e8f0] px-5 py-4 flex items-center justify-between gap-2"
        >
          <span
            class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#eff6ff] border border-[#bfdbfe] text-[13px] font-semibold text-[#1d4ed8]"
          >
            <span class="size-2 rounded-full bg-[#2563eb]" aria-hidden="true"></span>
            Agente W
          </span>
          <span class="text-[12px] text-[#64748b]">
            {agentStats.total} exp. · {agentStats.analyzed} analisados
          </span>
        </div>

        <table class="w-full text-left border-collapse">
          <tbody>
            {#each overallRows as row, idx}
              <tr class={idx > 0 ? 'border-t border-[#f1f5f9]' : ''}>
                <td class="px-5 py-3 text-[13px] font-medium text-[#334155]">{row.label}</td>
                <td class="px-5 py-3 text-right font-mono text-[13px] font-semibold text-[#0f172a]">
                  {getMetricValue(agentStats, row.key)}
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>

      <div
        class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_2px_rgba(0,0,0,0.05)] overflow-hidden"
      >
        <div
          class="bg-[#f8fafc]/70 border-b border-[#e2e8f0] px-5 py-4 flex items-center justify-between gap-2"
        >
          <span
            class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#ecfdf5] border border-[#a7f3d0] text-[13px] font-semibold text-[#047857]"
          >
            <span class="size-2 rounded-full bg-[#10b981]" aria-hidden="true"></span>
            Gemini
          </span>
          <span class="text-[12px] text-[#64748b]">
            {geminiStats.total} exp. · {geminiStats.analyzed} analisados
          </span>
        </div>

        <table class="w-full text-left border-collapse">
          <tbody>
            {#each overallRows as row, idx}
              <tr class={idx > 0 ? 'border-t border-[#f1f5f9]' : ''}>
                <td class="px-5 py-3 text-[13px] font-medium text-[#334155]">{row.label}</td>
                <td class="px-5 py-3 text-right font-mono text-[13px] font-semibold text-[#0f172a]">
                  {getMetricValue(geminiStats, row.key)}
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    </div>

    <!-- Taxas por dificuldade -->
    <div
      class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_2px_rgba(0,0,0,0.05)] overflow-hidden"
    >
      <div class="bg-[#f8fafc]/70 border-b border-[#e2e8f0] px-5 py-4">
        <h3 class="font-bold text-[16px] leading-[24px] text-[#1e293b]">Taxas por dificuldade</h3>
        <p class="text-[12px] text-[#64748b]">Desempenho agregado por nível de dificuldade.</p>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse">
          <thead>
            <tr class="bg-[#f8fafc]/40 border-b border-[#e2e8f0]">
              <th class="px-5 py-3 text-[12px] font-semibold uppercase text-[#94a3b8]">Dificuldade</th>
              <th class="px-5 py-3 text-[12px] font-semibold uppercase text-[#1d4ed8]">Agente W</th>
              <th class="px-5 py-3 text-[12px] font-semibold uppercase text-[#047857]">Gemini</th>
            </tr>
          </thead>
          <tbody>
            {#each difficultyRows as difficulty, idx}
              <tr class={idx > 0 ? 'border-t border-[#f1f5f9]' : ''}>
                <td class="px-5 py-3.5 align-top font-semibold text-[13px] text-[#1e293b]">
                  {difficultyLabels[difficulty]}
                </td>
                <td class="px-5 py-3.5 align-top font-mono text-[12px] leading-[19px] text-[#334155]">
                  {#each getBucketLines(getBucket(agentStats, difficulty, 'difficulties')) as line}
                    <div>{line}</div>
                  {/each}
                </td>
                <td class="px-5 py-3.5 align-top font-mono text-[12px] leading-[19px] text-[#334155]">
                  {#each getBucketLines(getBucket(geminiStats, difficulty, 'difficulties')) as line}
                    <div>{line}</div>
                  {/each}
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    </div>

    <!-- Taxas por estrutura lógica -->
    <div
      class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_2px_rgba(0,0,0,0.05)] overflow-hidden"
    >
      <div class="bg-[#f8fafc]/70 border-b border-[#e2e8f0] px-5 py-4">
        <h3 class="font-bold text-[16px] leading-[24px] text-[#1e293b]">
          Taxas por tipo de estrutura lógica
        </h3>
        <p class="text-[12px] text-[#64748b]">
          Classificação heurística com base nas fórmulas do problema.
        </p>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse">
          <thead>
            <tr class="bg-[#f8fafc]/40 border-b border-[#e2e8f0]">
              <th class="px-5 py-3 text-[12px] font-semibold uppercase text-[#94a3b8]">Estrutura</th>
              <th class="px-5 py-3 text-[12px] font-semibold uppercase text-[#1d4ed8]">Agente W</th>
              <th class="px-5 py-3 text-[12px] font-semibold uppercase text-[#047857]">Gemini</th>
            </tr>
          </thead>
          <tbody>
            {#each structureRows as structure, idx}
              <tr class={idx > 0 ? 'border-t border-[#f1f5f9]' : ''}>
                <td class="px-5 py-3.5 align-top font-semibold text-[13px] text-[#1e293b]">
                  {structure}
                </td>
                <td class="px-5 py-3.5 align-top font-mono text-[12px] leading-[19px] text-[#334155]">
                  {#each getBucketLines(getBucket(agentStats, structure, 'structures')) as line}
                    <div>{line}</div>
                  {/each}
                </td>
                <td class="px-5 py-3.5 align-top font-mono text-[12px] leading-[19px] text-[#334155]">
                  {#each getBucketLines(getBucket(geminiStats, structure, 'structures')) as line}
                    <div>{line}</div>
                  {/each}
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    </div>

    <!-- Frequência de erros por tipo -->
    <div
      class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_2px_rgba(0,0,0,0.05)] overflow-hidden"
    >
      <div class="bg-[#f8fafc]/70 border-b border-[#e2e8f0] px-5 py-4">
        <h3 class="font-bold text-[16px] leading-[24px] text-[#1e293b]">
          Frequência de erros por tipo
        </h3>
        <p class="text-[12px] text-[#64748b]">
          Distribuição dos principais erros detectados pela análise estruturada.
        </p>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse">
          <thead>
            <tr class="bg-[#f8fafc]/40 border-b border-[#e2e8f0]">
              <th class="px-5 py-3 text-[12px] font-semibold uppercase text-[#94a3b8]">Erro</th>
              <th class="px-5 py-3 text-[12px] font-semibold uppercase text-[#1d4ed8]">Agente W</th>
              <th class="px-5 py-3 text-[12px] font-semibold uppercase text-[#047857]">Gemini</th>
            </tr>
          </thead>
          <tbody>
            {#each errorRows as errorType, idx}
              <tr class={idx > 0 ? 'border-t border-[#f1f5f9]' : ''}>
                <td class="px-5 py-3 text-[13px] font-medium text-[#1e293b]">{errorType}</td>
                <td class="px-5 py-3 font-mono text-[13px] font-semibold text-[#e11d48]">
                  {formatErrorCell(agentStats, errorType)}
                </td>
                <td class="px-5 py-3 font-mono text-[13px] font-semibold text-[#e11d48]">
                  {formatErrorCell(geminiStats, errorType)}
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    </div>

    <div
      class="bg-[#eff6ff] border border-[#bfdbfe] rounded-[12px] px-4 py-3 text-[12px] text-[#1d4ed8]"
    >
      Métricas calculadas a partir dos experimentos salvos com análise estruturada disponível.
    </div>
  {/if}
</div>
