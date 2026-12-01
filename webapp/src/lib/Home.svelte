<script lang="ts">
import TutorHeader from './TutorHeader.svelte';
import tutorProblemsIcon from '../assets/tutor-problems-icon.svg';
</script>

<div class="tutor-home min-h-screen w-full flex flex-col bg-[#f8fafc] text-[#0f172a]">
  <TutorHeader />

  <main class="flex-1 flex items-center justify-center px-6 sm:px-8 py-12">
    <div class="w-full max-w-[672px] flex flex-col gap-[32px]">
      <section class="flex flex-col items-center gap-[12px] pt-[2px] text-center">
        <h1 class="font-bold text-[36px] leading-[40px] tracking-[-0.9px] text-[#0f172a]">
          Mensagem inicial
        </h1>
        <p class="max-w-[576px] text-[18px] leading-[28px] font-normal text-[#475569]">
          O <strong class="font-bold">Agente Tutor</strong>
        </p>
      </section>

      <section
        aria-label="Acessos principais"
        class="grid grid-cols-1 sm:grid-cols-2 gap-[20px] pt-[8px] w-full"
      >
        <a
          href="#/pratica"
          class="group bg-white border border-[#e2e8f0] rounded-[16px] p-[24px] min-h-[218px] flex flex-col justify-between shadow-[0px_1px_1px_rgba(0,0,0,0.05)] transition-all duration-200 hover:-translate-y-0.5 hover:border-[#c7d2fe] hover:shadow-[0px_10px_25px_-5px_rgba(15,23,42,0.08)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4f46e5] focus-visible:ring-offset-2 motion-reduce:transition-none motion-reduce:hover:translate-y-0"
        >
          <div class="flex flex-col gap-[4px] items-start w-full">
            <div
              class="bg-[#eef2ff] flex items-center justify-center rounded-[12px] size-[44px] shrink-0"
              aria-hidden="true"
            >
              <img
                src={tutorProblemsIcon}
                alt=""
                width="24"
                height="24"
                class="block w-[24px] h-[24px] shrink-0"
              />
            </div>

            <h2 class="pt-[12px] font-semibold text-[18px] leading-[28px] text-[#0f172a] w-full">
              Problemas
            </h2>

            <p class="font-normal text-[14px] leading-[20px] text-[#64748b] w-full">
              Gere problemas práticos e resolva com apoio de multiagentes
            </p>
          </div>

          <div class="pt-[20px] w-full">
            <span
              class="inline-flex items-center font-semibold text-[12px] leading-[16px] text-[#4f46e5] transition-transform duration-200 group-hover:translate-x-0.5 motion-reduce:transition-none"
            >
              Acessar ambiente de prática →
            </span>
          </div>
        </a>

        <a
          href="#/metricas"
          class="group bg-white border border-[#e2e8f0] rounded-[16px] p-[24px] min-h-[218px] flex flex-col justify-between shadow-[0px_1px_1px_rgba(0,0,0,0.05)] transition-all duration-200 hover:-translate-y-0.5 hover:border-[#fde68a] hover:shadow-[0px_10px_25px_-5px_rgba(15,23,42,0.08)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#d97706] focus-visible:ring-offset-2 motion-reduce:transition-none motion-reduce:hover:translate-y-0"
        >
          <div class="flex flex-col gap-[4px] items-start w-full">
            <div
              class="bg-[#fffbeb] flex items-center justify-center rounded-[12px] size-[44px] shrink-0"
              aria-hidden="true"
            >
              <span class="text-[20px] leading-[28px] text-[#d97706]">📊</span>
            </div>

            <h2 class="pt-[12px] font-semibold text-[18px] leading-[28px] text-[#0f172a] w-full">
              Dashboard
            </h2>

            <p class="font-normal text-[14px] leading-[20px] text-[#64748b] w-full">
              Acompanhe seus acertos, erros e dicas
            </p>
          </div>

          <div class="pt-[20px] w-full">
            <span
              class="inline-flex items-center font-semibold text-[12px] leading-[16px] text-[#d97706] transition-transform duration-200 group-hover:translate-x-0.5 motion-reduce:transition-none"
            >
              Ver métricas em tempo real →
            </span>
          </div>
        </a>
      </section>
    </div>
  </main>
</div>

<style>
  .tutor-home {
    font-family: 'Inter', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  }
</style>
