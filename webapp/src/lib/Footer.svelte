<script lang="ts">
import { authStore } from './authStore';

interface Props {
  variant?: 'tutor' | 'legacy';
}

let { variant = 'tutor' }: Props = $props();
</script>

{#if variant === 'tutor'}
  <footer
    class="tutor-footer bg-white border-t border-[#e2e8f0] w-full shrink-0 px-4 sm:px-8 py-4"
  >
    <div class="max-w-[1216px] mx-auto flex flex-col sm:flex-row items-center justify-between gap-3">
      <div class="flex flex-wrap items-center justify-center sm:justify-start gap-2 text-[12px] leading-[16px] text-[#64748b]">
        <span class="inline-flex items-center gap-1.5 font-semibold text-[#0f172a]">
          <span
            class="bg-[#2563eb] text-white rounded-[6px] size-[20px] inline-flex items-center justify-center text-[11px] font-bold"
            aria-hidden="true"
          >
            T
          </span>
          TutorIA
        </span>
        <span class="text-[#cbd5e1]" aria-hidden="true">•</span>
        <span>Sistema Tutor Multiagente</span>
        <span class="text-[#cbd5e1]" aria-hidden="true">•</span>
        <span>Projeto da disciplina de IA — Mestrado</span>
      </div>

      <nav aria-label="Links do rodapé" class="flex flex-wrap items-center justify-center gap-4 text-[12px] leading-[16px] font-medium text-[#64748b]">
        {#if $authStore}
          <a href="#/" class="hover:text-[#2563eb] transition-colors">Início</a>
          <a href="#/pratica" class="hover:text-[#2563eb] transition-colors">Prática</a>
          <a href="#/metricas" class="hover:text-[#2563eb] transition-colors">Dashboard</a>
          <a href="#/configuracoes" class="hover:text-[#2563eb] transition-colors">Configurações</a>
        {:else}
          <a href="#/login" class="hover:text-[#2563eb] transition-colors">Entrar</a>
          <a href="#/cadastro" class="hover:text-[#2563eb] transition-colors">Cadastro</a>
        {/if}
      </nav>
    </div>
  </footer>
{:else}
  <footer
    class="bg-base-300 border-t border-base-content/10 w-full shrink-0 px-4 sm:px-8 py-4 text-base-content/70"
  >
    <div class="container mx-auto flex flex-col sm:flex-row items-center justify-between gap-3 text-xs">
      <div class="flex flex-wrap items-center justify-center sm:justify-start gap-2">
        <span class="font-semibold text-primary">TutorIA</span>
        <span class="opacity-40" aria-hidden="true">•</span>
        <span>Sistema Tutor Multiagente</span>
        <span class="opacity-40" aria-hidden="true">•</span>
        <span>Projeto da disciplina de IA — Mestrado</span>
      </div>

      <nav aria-label="Links do rodapé" class="flex flex-wrap items-center justify-center gap-4 font-medium">
        <a href="#/" class="hover:text-primary transition-colors">Início</a>
        <a href="#/pratica" class="hover:text-primary transition-colors">Prática</a>
        <a href="#/metricas" class="hover:text-primary transition-colors">Dashboard</a>
        <a href="#/configuracoes" class="hover:text-primary transition-colors">Configurações</a>
      </nav>
    </div>
  </footer>
{/if}

<style>
  .tutor-footer {
    font-family: 'Inter', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  }
</style>
