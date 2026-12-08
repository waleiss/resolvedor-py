<script lang="ts">
import { tick } from 'svelte';
import { askGuideAgent } from './api';
import { getAuthToken } from './authStore';
import { learningStore } from './learningStore';
import guideBulbIcon from '../assets/guide-bulb-icon.svg';
import guideChatIcon from '../assets/guide-chat-icon.svg';

export interface GuideProblemContext {
  id: string;
  title: string;
  premises: string[];
  conclusion: string;
  difficulty?: string;
  lastAttemptSolution?: string;
  lastEvaluationErrors?: string[];
}

interface ChatMessage {
  id: number;
  sender: 'agent' | 'student';
  text: string;
  stageLabel?: string;
}

const POLYA_STAGE_LABELS: Record<string, string> = {
  comprehension: 'Compreensão',
  planning: 'Planejamento',
  development: 'Desenvolvimento',
  verification: 'Verificação'
};

interface Props {
  open?: boolean;
  problem: GuideProblemContext | null;
}

let { open = $bindable(false), problem }: Props = $props();

let inputText = $state('');
let hintCount = $state(0);
let loading = $state(false);
let messages = $state<ChatMessage[]>([]);
let messagesContainer = $state<HTMLDivElement | null>(null);
let lastProblemId = $state<string | null>(null);
let nextMessageId = 1;

const hasStiErrorContext = $derived((problem?.lastEvaluationErrors?.length ?? 0) > 0);

function createWelcomeMessage(current: GuideProblemContext | null): ChatMessage {
  if (!current) {
    return {
      id: nextMessageId++,
      sender: 'agent',
      text: 'Olá! Sou o Agente Guia. Posso te dar dicas passo a passo sobre regras de inferência sem entregar a resposta pronta e sem dizer se está certo ou errado.'
    };
  }

  return {
    id: nextMessageId++,
    sender: 'agent',
    text: `Olá! Estou acompanhando o desafio "${current.title}". Peça quantas dicas precisar — vou te orientar no raciocínio sem entregar a resposta pronta. Para validar se sua solução está correta, use o botão "Enviar Solução para o STI".`
  };
}

$effect(() => {
  const currentId = problem?.id ?? 'none';
  if (currentId !== lastProblemId) {
    lastProblemId = currentId;
    hintCount = 0;
    loading = false;
    messages = [createWelcomeMessage(problem)];
  }
});

async function scrollToBottom() {
  await tick();
  if (messagesContainer) {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
  }
}

async function sendStudentMessage(text: string) {
  const trimmed = text.trim();
  if (!trimmed || loading) return;

  const previousHistory = messages.map((m) => ({
    sender: m.sender,
    text: m.text
  }));

  messages = [
    ...messages,
    {
      id: nextMessageId++,
      sender: 'student',
      text: trimmed
    }
  ];
  inputText = '';
  loading = true;
  await scrollToBottom();

  hintCount += 1;
  const currentHintNumber = hintCount;

  if (problem) {
    const diff = (problem.difficulty ?? 'medium').toLowerCase();
    const diffLabel = diff === 'easy' ? 'Fácil' : diff === 'hard' ? 'Difícil' : 'Médio';
    learningStore.recordHintRequested(
      {
        id: problem.id,
        title: problem.title,
        topic: `Lógica Proposicional • ${diffLabel}`
      },
      currentHintNumber
    );
  }

  let reply = '';
  let stageLabel: string | undefined = undefined;
  try {
    if (!problem) {
      reply =
        'Selecione ou gere um desafio no Agente Tutor para que eu possa te orientar com dicas específicas sobre as premissas.';
    } else {
      const response = await askGuideAgent(
        {
          problemId: problem.id,
          problemTitle: problem.title,
          premises: problem.premises,
          conclusion: problem.conclusion,
          userMessage: trimmed,
          history: previousHistory,
          lastAttemptSolution: problem.lastAttemptSolution ?? '',
          lastEvaluationErrors: problem.lastEvaluationErrors ?? [],
          hintNumber: currentHintNumber
        },
        getAuthToken()
      );
      reply = response.reply;
      if (response.assistant_stage && POLYA_STAGE_LABELS[response.assistant_stage]) {
        const modeTag = response.reasoning_mode === 'semantic' ? 'Semântico ⊨' : 'Sintático ⊢';
        stageLabel = `${POLYA_STAGE_LABELS[response.assistant_stage]} • ${modeTag}`;
      }
    }
  } catch {
    reply =
      'Não consegui consultar o servidor do Agente Guia agora. Como dica, observe o conectivo principal de cada premissa e teste qual regra de inferência aproxima você da conclusão — depois valide sua tentativa no STI.';
  } finally {
    loading = false;
  }

  messages = [
    ...messages,
    {
      id: nextMessageId++,
      sender: 'agent',
      text: reply,
      stageLabel
    }
  ];
  await scrollToBottom();
}

function handleSubmit(event: SubmitEvent) {
  event.preventDefault();
  sendStudentMessage(inputText);
}

function handleKeydown(event: KeyboardEvent) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    sendStudentMessage(inputText);
  }
}

$effect(() => {
  if (open) {
    scrollToBottom();
  }
});
</script>

<div class="fixed bottom-4 right-4 sm:bottom-5 sm:right-8 z-50 flex flex-col items-end">
  {#if open}
    <section
      aria-label="Chat do Agente Guia"
      class="mb-3 w-[calc(100vw-2rem)] sm:w-[400px] h-[460px] bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_25px_50px_-12px_rgba(0,0,0,0.25)] overflow-hidden flex flex-col"
    >
      <!-- Header Verde -->
      <div class="bg-[#059669] px-[16px] py-[12px] flex items-center justify-between gap-2 shrink-0">
        <div class="flex items-center gap-[10px] min-w-0">
          <div
            class="bg-white/15 rounded-[8px] size-[32px] flex items-center justify-center shrink-0"
            aria-hidden="true"
          >
            <img
              src={guideBulbIcon}
              alt=""
              width="20"
              height="20"
              class="block w-[20px] h-[20px] shrink-0"
            />
          </div>
          <div class="min-w-0">
            <h2 class="font-semibold text-[14px] leading-[17.5px] text-white truncate">
              Agente Guia (Dicas)
            </h2>
            <p class="font-normal text-[11px] leading-[16.5px] text-[#d1fae5] truncate">
              Chat de apoio sem resposta pronta
            </p>
          </div>
        </div>

        <div class="flex items-center gap-2 shrink-0">
          <span
            class="bg-[#047857]/80 px-[8px] py-[2px] rounded-full font-medium text-[11px] leading-[16.5px] text-white"
          >
            {hintCount} {hintCount === 1 ? 'dica' : 'dicas'}
          </span>
          <button
            type="button"
            onclick={() => (open = false)}
            aria-label="Fechar chat do Agente Guia"
            class="size-6 rounded-full flex items-center justify-center text-white/80 hover:text-white hover:bg-white/15 transition-colors cursor-pointer"
          >
            ✕
          </button>
        </div>
      </div>

      {#if hasStiErrorContext}
        <div
          class="bg-[#ecfdf5] border-b border-[#a7f3d0] px-[14px] py-[6px] text-[11px] leading-[15px] text-[#065f46] flex items-center gap-1.5 shrink-0"
        >
          <span aria-hidden="true">💡</span>
          <span>O Agente Guia já tem acesso ao erro da sua última tentativa no STI.</span>
        </div>
      {/if}

      <!-- Mensagens -->
      <div
        bind:this={messagesContainer}
        class="flex-1 overflow-y-auto bg-[#f8fafc]/80 p-[14px] flex flex-col gap-[12px]"
      >
        {#each messages as msg (msg.id)}
          {#if msg.sender === 'agent'}
            <div class="flex items-start gap-[8px] w-full">
              <div
                class="bg-[#d1fae5] border border-[#a7f3d0] rounded-full size-[24px] flex items-center justify-center shrink-0"
                aria-hidden="true"
              >
                <span class="font-bold text-[11px] leading-[16.5px] text-[#047857]">G</span>
              </div>
              <div
                class="bg-white border border-[#e2e8f0] shadow-[0_1px_1px_rgba(0,0,0,0.05)] rounded-tl-[2px] rounded-tr-[16px] rounded-br-[16px] rounded-bl-[16px] px-[14px] py-[8px] max-w-[310px] text-[12px] leading-[17px] text-[#334155] whitespace-pre-line break-words"
              >
                {#if msg.stageLabel}
                  <div class="mb-1 text-[10px] font-semibold uppercase tracking-[0.4px] text-[#047857]">
                    Assistente: {msg.stageLabel}
                  </div>
                {/if}
                {msg.text}
              </div>
            </div>
          {:else}
            <div class="flex items-start justify-end w-full">
              <div
                class="bg-[#1e293b] shadow-[0_1px_1px_rgba(0,0,0,0.05)] rounded-tl-[16px] rounded-tr-[2px] rounded-br-[16px] rounded-bl-[16px] px-[14px] py-[8px] max-w-[310px] text-[12px] leading-[17px] text-white whitespace-pre-line break-words"
              >
                {msg.text}
              </div>
            </div>
          {/if}
        {/each}

        {#if loading}
          <div class="flex items-start gap-[8px] w-full">
            <div
              class="bg-[#d1fae5] border border-[#a7f3d0] rounded-full size-[24px] flex items-center justify-center shrink-0"
              aria-hidden="true"
            >
              <span class="font-bold text-[11px] leading-[16.5px] text-[#047857]">G</span>
            </div>
            <div
              class="bg-white border border-[#e2e8f0] rounded-tl-[2px] rounded-tr-[16px] rounded-br-[16px] rounded-bl-[16px] px-[14px] py-[8px] text-[12px] leading-[17px] text-[#64748b] italic"
            >
              Pensando em uma dica...
            </div>
          </div>
        {/if}
      </div>

      <!-- Rodapé Input -->
      <div class="bg-white border-t border-[#e2e8f0] p-[12px] flex flex-col gap-[8px] shrink-0">
        <div class="flex flex-wrap gap-[6px]">
          <button
            type="button"
            disabled={loading}
            onclick={() => sendStudentMessage('Por onde começar?')}
            class="bg-[#ecfdf5] hover:bg-[#d1fae5] disabled:opacity-50 border border-[#a7f3d0] rounded-[8px] px-[8px] py-[4px] font-medium text-[11px] leading-[16.5px] text-[#065f46] transition-colors cursor-pointer"
          >
            Por onde começar?
          </button>
          <button
            type="button"
            disabled={loading}
            onclick={() => sendStudentMessage('Me dê uma dica para o próximo passo')}
            class="bg-[#ecfdf5] hover:bg-[#d1fae5] disabled:opacity-50 border border-[#a7f3d0] rounded-[8px] px-[8px] py-[4px] font-medium text-[11px] leading-[16.5px] text-[#065f46] transition-colors cursor-pointer"
          >
            Dica
          </button>
          {#if hasStiErrorContext}
            <button
              type="button"
              disabled={loading}
              onclick={() =>
                sendStudentMessage('Pode me dar uma dica sobre o erro da minha última tentativa?')}
              class="bg-[#fffbeb] hover:bg-[#fef3c7] disabled:opacity-50 border border-[#fde68a] rounded-[8px] px-[8px] py-[4px] font-medium text-[11px] leading-[16.5px] text-[#b45309] transition-colors cursor-pointer"
            >
              Dica sobre meu erro
            </button>
          {/if}
        </div>

        <form onsubmit={handleSubmit} class="flex items-end gap-[6px] w-full">
          <textarea
            bind:value={inputText}
            rows={2}
            disabled={loading}
            onkeydown={handleKeydown}
            placeholder="Tire sua dúvida com o Agente Guia... (Enter envia, Shift+Enter quebra linha)"
            class="flex-1 min-w-0 bg-white border border-[#cbd5e1] rounded-[12px] px-[12px] py-[8px] text-[12px] leading-[16px] text-[#0f172a] placeholder:text-[#94a3b8] focus:outline-none focus:border-[#059669] focus:ring-2 focus:ring-[#059669]/20 resize-none"
          ></textarea>
          <button
            type="submit"
            disabled={loading || !inputText.trim()}
            class="bg-[#059669] hover:bg-[#047857] disabled:opacity-50 px-[14px] py-[10px] rounded-[12px] font-semibold text-[12px] leading-[16px] text-white transition-colors shrink-0 cursor-pointer"
          >
            {loading ? '...' : 'Enviar'}
          </button>
        </form>
      </div>
    </section>
  {/if}

  <!-- Bolha Flutuante -->
  <button
    type="button"
    onclick={() => (open = !open)}
    aria-expanded={open}
    class="relative bg-[#059669] hover:bg-[#047857] border border-[#10b981] shadow-[0px_10px_15px_-3px_rgba(0,0,0,0.1),0px_4px_6px_-4px_rgba(0,0,0,0.1)] inline-flex items-center gap-[10px] px-[16px] py-[12px] rounded-full text-white font-semibold text-[14px] leading-[20px] transition-all duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#059669] focus-visible:ring-offset-2 cursor-pointer"
  >
    {#if hasStiErrorContext && !open}
      <span
        class="absolute -top-1 -right-1 size-3.5 rounded-full bg-[#f59e0b] border-2 border-white"
        aria-hidden="true"
      ></span>
    {/if}
    <img
      src={guideChatIcon}
      alt=""
      width="20"
      height="20"
      class="block w-[20px] h-[20px] shrink-0"
    />
    <span class="pr-[4px]">Agente Guia (Chat)</span>
  </button>
</div>
