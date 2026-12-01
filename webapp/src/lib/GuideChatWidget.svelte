<script lang="ts">
import { tick } from 'svelte';
import { learningStore } from './learningStore';
import guideBulbIcon from '../assets/guide-bulb-icon.svg';
import guideChatIcon from '../assets/guide-chat-icon.svg';

export interface GuideProblemContext {
  id: string;
  title: string;
  premises: string[];
  conclusion: string;
  difficulty?: string;
}

interface ChatMessage {
  id: number;
  sender: 'agent' | 'student';
  text: string;
}

interface Props {
  open?: boolean;
  problem: GuideProblemContext | null;
}

let { open = $bindable(false), problem }: Props = $props();

let inputText = $state('');
let hintCount = $state(0);
let messages = $state<ChatMessage[]>([]);
let messagesContainer = $state<HTMLDivElement | null>(null);
let lastProblemId = $state<string | null>(null);
let nextMessageId = 1;

function createWelcomeMessage(current: GuideProblemContext | null): ChatMessage {
  if (!current) {
    return {
      id: nextMessageId++,
      sender: 'agent',
      text: 'Olá! Sou o Agente Guia. Posso te dar dicas passo a passo sobre regras de inferência sem entregar a resposta pronta.'
    };
  }

  return {
    id: nextMessageId++,
    sender: 'agent',
    text: `Olá! Estou acompanhando o desafio "${current.title}". Se travar em alguma inferência, me pergunte por onde começar ou peça uma dica!`
  };
}

$effect(() => {
  const currentId = problem?.id ?? 'none';
  if (currentId !== lastProblemId) {
    lastProblemId = currentId;
    hintCount = 0;
    messages = [createWelcomeMessage(problem)];
  }
});

function buildContextualHint(query: string, current: GuideProblemContext | null, level: number): string {
  if (!current) {
    return 'Primeiro selecione ou gere um problema no Agente Tutor para que eu possa analisar as premissas com você.';
  }

  const normalized = query.toLowerCase();
  const joinedPremises = current.premises.join(' ');
  const hasImp = joinedPremises.includes('→') || joinedPremises.includes('->');
  const hasOr = joinedPremises.includes('∨');
  const hasAnd = joinedPremises.includes('∧');
  const hasNot = joinedPremises.includes('¬');
  const hasBiImp = joinedPremises.includes('↔');

  const candidateRules: string[] = [];
  if (hasImp) candidateRules.push('Modus Ponens', 'Modus Tollens', 'Silogismo Hipotético');
  if (hasOr) candidateRules.push('Silogismo Disjuntivo', 'Dilema Construtivo');
  if (hasAnd) candidateRules.push('Simplificação', 'Conjunção');
  if (hasNot) candidateRules.push('Dupla Negação', 'De Morgan', 'Transposição');
  if (hasBiImp) candidateRules.push('Equivalência Material');

  if (normalized.includes('começar') || normalized.includes('comecar') || level === 1) {
    return `Observe onde o alvo "${current.conclusion}" aparece nas premissas (1 a ${current.premises.length}). Identifique primeiro qual premissa já está isolada ou pode ser simplificada para destravar as demais.`;
  }

  if (level === 2 && candidateRules.length > 0) {
    return `Pelos conectivos presentes nas premissas, vale investigar regras como: ${candidateRules.slice(0, 3).join(', ')}. Qual par de premissas combina melhor com uma delas?`;
  }

  if (normalized.includes('formato') || normalized.includes('escrever') || normalized.includes('como')) {
    return `No campo "Sua Solução Final", escreva um passo por linha no formato:\n(${current.premises.length + 1}) | expressão | Nome da Regra | linhas\nEx.: (${current.premises.length + 1}) | ${current.conclusion} | Modus Ponens | 1, 2`;
  }

  return `Tente deduzir um passo intermediário a partir da premissa (1) "${current.premises[0] ?? ''}" e verifique se ela se conecta com outra linha para aproximar você de "${current.conclusion}".`;
}

async function scrollToBottom() {
  await tick();
  if (messagesContainer) {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
  }
}

async function sendStudentMessage(text: string) {
  const trimmed = text.trim();
  if (!trimmed) return;

  messages = [
    ...messages,
    {
      id: nextMessageId++,
      sender: 'student',
      text: trimmed
    }
  ];
  inputText = '';
  await scrollToBottom();

  hintCount += 1;
  if (problem) {
    const diff = (problem.difficulty ?? 'medium').toLowerCase();
    const diffLabel = diff === 'easy' ? 'Fácil' : diff === 'hard' ? 'Difícil' : 'Médio';
    learningStore.recordHintRequested(
      {
        id: problem.id,
        title: problem.title,
        topic: `Lógica Proposicional • ${diffLabel}`
      },
      hintCount
    );
  }
  const reply = buildContextualHint(trimmed, problem, hintCount);

  messages = [
    ...messages,
    {
      id: nextMessageId++,
      sender: 'agent',
      text: reply
    }
  ];
  await scrollToBottom();
}

function handleSubmit(event: SubmitEvent) {
  event.preventDefault();
  sendStudentMessage(inputText);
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
      class="mb-3 w-[calc(100vw-2rem)] sm:w-[384px] h-[420px] bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_25px_50px_-12px_rgba(0,0,0,0.25)] overflow-hidden flex flex-col"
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
                class="bg-white border border-[#e2e8f0] shadow-[0_1px_1px_rgba(0,0,0,0.05)] rounded-tl-[2px] rounded-tr-[16px] rounded-br-[16px] rounded-bl-[16px] px-[14px] py-[8px] max-w-[300px] text-[12px] leading-[17px] text-[#334155] whitespace-pre-line"
              >
                {msg.text}
              </div>
            </div>
          {:else}
            <div class="flex items-start justify-end w-full">
              <div
                class="bg-[#1e293b] shadow-[0_1px_1px_rgba(0,0,0,0.05)] rounded-tl-[16px] rounded-tr-[2px] rounded-br-[16px] rounded-bl-[16px] px-[14px] py-[8px] max-w-[300px] text-[12px] leading-[17px] text-white whitespace-pre-line"
              >
                {msg.text}
              </div>
            </div>
          {/if}
        {/each}
      </div>

      <!-- Rodapé Input -->
      <div class="bg-white border-t border-[#e2e8f0] p-[12px] flex flex-col gap-[8px] shrink-0">
        <div class="flex flex-wrap gap-[6px]">
          <button
            type="button"
            onclick={() => sendStudentMessage('Por onde começar?')}
            class="bg-[#ecfdf5] hover:bg-[#d1fae5] border border-[#a7f3d0] rounded-[8px] px-[8px] py-[4px] font-medium text-[11px] leading-[16.5px] text-[#065f46] transition-colors cursor-pointer"
          >
            Por onde começar?
          </button>
          <button
            type="button"
            onclick={() => sendStudentMessage('Dica')}
            class="bg-[#ecfdf5] hover:bg-[#d1fae5] border border-[#a7f3d0] rounded-[8px] px-[8px] py-[4px] font-medium text-[11px] leading-[16.5px] text-[#065f46] transition-colors cursor-pointer"
          >
            Dica
          </button>
          <button
            type="button"
            onclick={() => sendStudentMessage('Como escrever o formato dos passos?')}
            class="bg-[#ecfdf5] hover:bg-[#d1fae5] border border-[#a7f3d0] rounded-[8px] px-[8px] py-[4px] font-medium text-[11px] leading-[16.5px] text-[#065f46] transition-colors cursor-pointer"
          >
            Formato
          </button>
        </div>

        <form onsubmit={handleSubmit} class="flex gap-[6px] w-full">
          <input
            type="text"
            bind:value={inputText}
            placeholder="Tire sua dúvida com o Agente Guia..."
            class="flex-1 min-w-0 bg-white border border-[#cbd5e1] rounded-[12px] px-[12px] py-[8px] text-[12px] leading-[16px] text-[#0f172a] placeholder:text-[#94a3b8] focus:outline-none focus:border-[#059669] focus:ring-2 focus:ring-[#059669]/20"
          />
          <button
            type="submit"
            disabled={!inputText.trim()}
            class="bg-[#059669] hover:bg-[#047857] disabled:opacity-50 px-[14px] py-[8px] rounded-[12px] font-semibold text-[12px] leading-[16px] text-white transition-colors shrink-0 cursor-pointer"
          >
            Enviar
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
    class="bg-[#059669] hover:bg-[#047857] border border-[#10b981] shadow-[0px_10px_15px_-3px_rgba(0,0,0,0.1),0px_4px_6px_-4px_rgba(0,0,0,0.1)] inline-flex items-center gap-[10px] px-[16px] py-[12px] rounded-full text-white font-semibold text-[14px] leading-[20px] transition-all duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#059669] focus-visible:ring-offset-2 cursor-pointer"
  >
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
