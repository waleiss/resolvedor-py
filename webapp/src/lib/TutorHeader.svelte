<script lang="ts">
import { replace } from 'svelte-spa-router';
import { authStore } from './authStore';

interface Props {
  challengeLabel?: string;
}

let { challengeLabel = '' }: Props = $props();

const firstName = $derived.by(() => {
  const name = ($authStore?.name ?? '').trim();
  return name ? name.split(/\s+/)[0] : 'Conta';
});

function handleLogout() {
  authStore.logout();
  replace('/login');
}
</script>

<header
  class="bg-white border-b border-[#e2e8f0] min-h-[64px] w-full shrink-0 px-4 sm:px-8 py-2.5 sm:py-0 flex flex-wrap items-center justify-between gap-3"
>
  <a
    href="#/"
    class="flex items-center gap-3 rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563eb] focus-visible:ring-offset-2"
  >
    <div
      class="bg-[#2563eb] shadow-[0_1px_1px_rgba(0,0,0,0.05)] flex items-center justify-center rounded-[12px] size-[36px] shrink-0"
      aria-hidden="true"
    >
      <span class="font-bold text-[18px] leading-[28px] text-white">T</span>
    </div>

    <div class="flex flex-col">
      <span class="font-bold text-[18px] leading-[22.5px] text-[#0f172a]">TutorIA</span>
      <span class="font-normal text-[12px] leading-[16px] text-[#64748b]">
        Sistema Tutor Multiagente
      </span>
    </div>
  </a>

  {#if challengeLabel}
    <div
      class="bg-[#f1f5f9] border border-[#e2e8f0] inline-flex items-center gap-[8px] px-[12px] py-[6px] rounded-full shrink-0"
    >
      <span class="size-[8px] rounded-full bg-[#2563eb] shrink-0" aria-hidden="true"></span>
      <span class="font-medium text-[14px] leading-[20px] text-[#334155]">
        {challengeLabel}
      </span>
    </div>
  {/if}

  <nav aria-label="Navegação e status dos agentes" class="flex flex-wrap items-center gap-2.5">
    <a
      href="#/metricas"
      class="inline-flex items-center gap-[6px] rounded-full bg-[#f1f5f9] border border-[#cbd5e1] px-[12px] py-[6px] text-[12px] leading-[16px] font-semibold text-[#1e293b] transition-colors duration-150 hover:bg-[#e2e8f0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563eb] focus-visible:ring-offset-2"
    >
      <span aria-hidden="true">📊</span>
      <span>Dashboard</span>
    </a>

    <span
      class="inline-flex items-center gap-[6px] rounded-full bg-[#eff6ff] border border-[#bfdbfe] px-[10px] py-[4px] text-[12px] leading-[16px] font-medium text-[#1d4ed8]"
    >
      <span class="size-[8px] rounded-full bg-[#3b82f6] shrink-0" aria-hidden="true"></span>
      <span>Agente Tutor</span>
    </span>

    <span
      class="inline-flex items-center gap-[6px] rounded-full bg-[#ecfdf5] border border-[#a7f3d0] px-[10px] py-[4px] text-[12px] leading-[16px] font-medium text-[#047857]"
    >
      <span class="size-[8px] rounded-full bg-[#10b981] shrink-0" aria-hidden="true"></span>
      <span>Agente Guia (Dicas)</span>
    </span>

    {#if $authStore}
      <a
        href="#/configuracoes"
        title="Configurações da conta"
        class="inline-flex items-center gap-[6px] rounded-full bg-white border border-[#cbd5e1] px-[12px] py-[6px] text-[12px] leading-[16px] font-semibold text-[#1e293b] transition-colors duration-150 hover:bg-[#f8fafc] hover:border-[#94a3b8] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563eb] focus-visible:ring-offset-2"
      >
        <span aria-hidden="true">⚙️</span>
        <span>{firstName}</span>
      </a>

      <button
        type="button"
        onclick={handleLogout}
        class="inline-flex items-center rounded-full bg-transparent hover:bg-[#fff1f2] border border-transparent hover:border-[#fecdd3] px-[10px] py-[6px] text-[12px] leading-[16px] font-medium text-[#64748b] hover:text-[#be123c] transition-colors cursor-pointer"
      >
        Sair
      </button>
    {/if}
  </nav>
</header>
