<script lang="ts">
import { replace } from 'svelte-spa-router';
import { authStore } from './authStore';
import PasswordInput from './PasswordInput.svelte';

let email = $state('');
let password = $state('');
let loading = $state(false);
let errorMessage = $state<string | null>(null);
let fieldErrors = $state<{ email?: string; password?: string }>({});

function clearFieldError(field: 'email' | 'password') {
  if (fieldErrors[field]) {
    fieldErrors = { ...fieldErrors, [field]: undefined };
  }
  errorMessage = null;
}

async function handleSubmit(event: SubmitEvent) {
  event.preventDefault();
  errorMessage = null;

  const nextErrors: { email?: string; password?: string } = {};
  const trimmedEmail = email.trim();

  if (!trimmedEmail) {
    nextErrors.email = 'Informe seu e-mail.';
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
    nextErrors.email = 'Informe um e-mail válido.';
  }

  if (!password) {
    nextErrors.password = 'Informe sua senha.';
  }

  fieldErrors = nextErrors;
  if (Object.keys(nextErrors).length > 0) {
    return;
  }

  loading = true;
  try {
    const result = await authStore.login({ email: trimmedEmail, password });
    if (!result.ok) {
      errorMessage = result.error ?? 'Não foi possível entrar.';
      return;
    }
    replace('/');
  } finally {
    loading = false;
  }
}
</script>

<main class="tutor-auth flex-1 w-full flex items-center justify-center bg-[#f8fafc] px-4 py-12 text-[#0f172a]">
  <div class="w-full max-w-[440px] flex flex-col gap-6">
    <!-- Identidade TutorIA -->
    <div class="flex flex-col items-center gap-3 text-center">
      <div
        class="bg-[#2563eb] shadow-[0_1px_2px_rgba(0,0,0,0.08)] flex items-center justify-center rounded-[14px] size-[44px]"
        aria-hidden="true"
      >
        <span class="font-bold text-[20px] leading-[28px] text-white">T</span>
      </div>
      <div>
        <h1 class="font-bold text-[22px] leading-[28px] text-[#0f172a]">TutorIA</h1>
        <p class="text-[13px] leading-[18px] text-[#64748b]">Sistema Tutor Multiagente</p>
      </div>
    </div>

    <!-- Card de Login -->
    <section
      aria-label="Login do estudante"
      class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_2px_rgba(0,0,0,0.05)] p-6 sm:p-8"
    >
      <div class="mb-6">
        <h2 class="font-bold text-[20px] leading-[28px] text-[#0f172a]">Entrar</h2>
        <p class="text-[13px] leading-[18px] text-[#64748b] mt-1">
          Use seu e-mail e senha cadastrados para acessar o ambiente.
        </p>
      </div>

      <form onsubmit={handleSubmit} novalidate class="flex flex-col gap-4">
        <div class="flex flex-col gap-1.5">
          <label for="login-email" class="text-[13px] font-semibold text-[#1e293b]">
            E-mail
          </label>
          <input
            id="login-email"
            type="email"
            autocomplete="email"
            aria-invalid={Boolean(fieldErrors.email)}
            bind:value={email}
            oninput={() => clearFieldError('email')}
            placeholder="seu.email@exemplo.com"
            class="w-full bg-white border rounded-[12px] px-3.5 py-2.5 text-[14px] leading-[20px] text-[#0f172a] placeholder:text-[#94a3b8] focus:outline-none focus:ring-2 {fieldErrors.email
              ? 'border-[#e11d48] focus:border-[#e11d48] focus:ring-[#e11d48]/20'
              : 'border-[#cbd5e1] focus:border-[#2563eb] focus:ring-[#2563eb]/20'}"
          />
          {#if fieldErrors.email}
            <p class="text-[12px] leading-[16px] text-[#e11d48]">{fieldErrors.email}</p>
          {/if}
        </div>

        <div class="flex flex-col gap-1.5">
          <label for="login-password" class="text-[13px] font-semibold text-[#1e293b]">
            Senha
          </label>
          <PasswordInput
            id="login-password"
            autocomplete="current-password"
            invalid={Boolean(fieldErrors.password)}
            bind:value={password}
            oninput={() => clearFieldError('password')}
            placeholder="Digite sua senha"
          />
          {#if fieldErrors.password}
            <p class="text-[12px] leading-[16px] text-[#e11d48]">{fieldErrors.password}</p>
          {/if}
        </div>

        {#if errorMessage}
          <div
            role="alert"
            class="bg-[#fef2f2] border border-[#fecaca] rounded-[10px] px-3.5 py-2.5 text-[12px] leading-[18px] text-[#b91c1c]"
          >
            {errorMessage}
          </div>
        {/if}

        <button
          type="submit"
          disabled={loading}
          class="mt-1 w-full bg-[#2563eb] hover:bg-[#1d4ed8] disabled:opacity-60 shadow-[0_1px_1px_rgba(0,0,0,0.05)] py-2.5 px-4 rounded-[12px] font-semibold text-[14px] leading-[20px] text-white transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563eb] focus-visible:ring-offset-2"
        >
          {loading ? 'Entrando...' : 'Entrar →'}
        </button>
      </form>

      <div class="mt-6 pt-5 border-t border-[#f1f5f9] text-center text-[13px] text-[#64748b]">
        Ainda não tem conta?
        <a href="#/cadastro" class="font-semibold text-[#2563eb] hover:text-[#1d4ed8] ml-1">
          Criar cadastro
        </a>
      </div>
    </section>
  </div>
</main>

<style>
  .tutor-auth {
    font-family: 'Inter', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  }
</style>
