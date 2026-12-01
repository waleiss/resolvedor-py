<script lang="ts">
interface Props {
  id: string;
  value: string;
  placeholder?: string;
  autocomplete?: AutoFill;
  invalid?: boolean;
  oninput?: () => void;
}

let {
  id,
  value = $bindable(''),
  placeholder = '',
  autocomplete = 'current-password',
  invalid = false,
  oninput
}: Props = $props();

let visible = $state(false);
</script>

<div class="relative w-full">
  <input
    {id}
    type={visible ? 'text' : 'password'}
    {autocomplete}
    aria-invalid={invalid}
    bind:value
    oninput={() => oninput?.()}
    {placeholder}
    class="w-full bg-white border rounded-[12px] pl-3.5 pr-10 py-2.5 text-[14px] leading-[20px] text-[#0f172a] placeholder:text-[#94a3b8] focus:outline-none focus:ring-2 {invalid
      ? 'border-[#e11d48] focus:border-[#e11d48] focus:ring-[#e11d48]/20'
      : 'border-[#cbd5e1] focus:border-[#2563eb] focus:ring-[#2563eb]/20'}"
  />
  <button
    type="button"
    onclick={() => (visible = !visible)}
    aria-label={visible ? 'Ocultar senha' : 'Mostrar senha'}
    aria-pressed={visible}
    class="absolute right-2.5 top-1/2 -translate-y-1/2 size-7 rounded-[8px] flex items-center justify-center text-[#64748b] hover:text-[#0f172a] hover:bg-[#f1f5f9] transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563eb]"
  >
    {#if visible}
      <svg
        width="18"
        height="18"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94" />
        <path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19" />
        <path d="M14.12 14.12a3 3 0 1 1-4.24-4.24" />
        <line x1="1" y1="1" x2="23" y2="23" />
      </svg>
    {:else}
      <svg
        width="18"
        height="18"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
        <circle cx="12" cy="12" r="3" />
      </svg>
    {/if}
  </button>
</div>
