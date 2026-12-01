<script lang="ts">
import { replace } from 'svelte-spa-router';
import { authStore } from './authStore';
import PasswordInput from './PasswordInput.svelte';
import DateInputBR, { parseBrDateToIso } from './DateInputBR.svelte';

interface RegisterErrors {
  name?: string;
  email?: string;
  birthDate?: string;
  password?: string;
  confirmPassword?: string;
}

let name = $state('');
let email = $state('');
let birthDate = $state('');
let password = $state('');
let confirmPassword = $state('');
let loading = $state(false);
let errorMessage = $state<string | null>(null);
let fieldErrors = $state<RegisterErrors>({});

function clearFieldError(field: keyof RegisterErrors) {
  if (fieldErrors[field]) {
    fieldErrors = { ...fieldErrors, [field]: undefined };
  }
  errorMessage = null;
}

async function handleSubmit(event: SubmitEvent) {
  event.preventDefault();
  errorMessage = null;

  const nextErrors: RegisterErrors = {};
  const trimmedName = name.trim();
  const trimmedEmail = email.trim();
  const parsedDate = parseBrDateToIso(birthDate);

  if (trimmedName.length < 2) {
    nextErrors.name = 'Informe seu nome completo.';
  }

  if (!trimmedEmail) {
    nextErrors.email = 'Informe seu e-mail.';
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
    nextErrors.email = 'Informe um e-mail válido.';
  }

  if (!parsedDate.iso) {
    nextErrors.birthDate = parsedDate.error ?? 'Informe uma data válida (dd/mm/aaaa).';
  }

  if (!password) {
    nextErrors.password = 'Informe uma senha.';
  } else if (password.length < 6) {
    nextErrors.password = 'A senha deve ter pelo menos 6 caracteres.';
  }

  if (!confirmPassword) {
    nextErrors.confirmPassword = 'Confirme sua senha.';
  } else if (password !== confirmPassword) {
    nextErrors.confirmPassword = 'As senhas não coincidem.';
  }

  fieldErrors = nextErrors;
  if (Object.keys(nextErrors).length > 0 || !parsedDate.iso) {
    return;
  }

  loading = true;
  try {
    const result = await authStore.register({
      name: trimmedName,
      email: trimmedEmail,
      birthDate: parsedDate.iso,
      password
    });

    if (!result.ok) {
      errorMessage = result.error ?? 'Não foi possível concluir o cadastro.';
      return;
    }

    replace('/');
  } finally {
    loading = false;
  }
}
</script>

<main class="tutor-auth flex-1 w-full flex items-center justify-center bg-[#f8fafc] px-4 py-10 text-[#0f172a]">
  <div class="w-full max-w-[460px] flex flex-col gap-6">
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

    <!-- Card de Cadastro -->
    <section
      aria-label="Cadastro de estudante"
      class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_2px_rgba(0,0,0,0.05)] p-6 sm:p-8"
    >
      <div class="mb-6">
        <h2 class="font-bold text-[20px] leading-[28px] text-[#0f172a]">
          Criar conta de estudante
        </h2>
        <p class="text-[13px] leading-[18px] text-[#64748b] mt-1">
          Preencha seus dados básicos para começar a praticar.
        </p>
      </div>

      <form onsubmit={handleSubmit} novalidate class="flex flex-col gap-4">
        <div class="flex flex-col gap-1.5">
          <label for="register-name" class="text-[13px] font-semibold text-[#1e293b]">
            Nome completo
          </label>
          <input
            id="register-name"
            type="text"
            autocomplete="name"
            aria-invalid={Boolean(fieldErrors.name)}
            bind:value={name}
            oninput={() => clearFieldError('name')}
            placeholder="Ex.: Maria Silva"
            class="w-full bg-white border rounded-[12px] px-3.5 py-2.5 text-[14px] leading-[20px] text-[#0f172a] placeholder:text-[#94a3b8] focus:outline-none focus:ring-2 {fieldErrors.name
              ? 'border-[#e11d48] focus:border-[#e11d48] focus:ring-[#e11d48]/20'
              : 'border-[#cbd5e1] focus:border-[#2563eb] focus:ring-[#2563eb]/20'}"
          />
          {#if fieldErrors.name}
            <p class="text-[12px] leading-[16px] text-[#e11d48]">{fieldErrors.name}</p>
          {/if}
        </div>

        <div class="flex flex-col gap-1.5">
          <label for="register-email" class="text-[13px] font-semibold text-[#1e293b]">
            E-mail
          </label>
          <input
            id="register-email"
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
          <label for="register-birthdate" class="text-[13px] font-semibold text-[#1e293b]">
            Data de nascimento
          </label>
          <DateInputBR
            id="register-birthdate"
            bind:value={birthDate}
            invalid={Boolean(fieldErrors.birthDate)}
            oninput={() => clearFieldError('birthDate')}
          />
          {#if fieldErrors.birthDate}
            <p class="text-[12px] leading-[16px] text-[#e11d48]">{fieldErrors.birthDate}</p>
          {/if}
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div class="flex flex-col gap-1.5">
            <label for="register-password" class="text-[13px] font-semibold text-[#1e293b]">
              Senha
            </label>
            <PasswordInput
              id="register-password"
              autocomplete="new-password"
              invalid={Boolean(fieldErrors.password)}
              bind:value={password}
              oninput={() => clearFieldError('password')}
              placeholder="Mínimo 6 caracteres"
            />
            {#if fieldErrors.password}
              <p class="text-[12px] leading-[16px] text-[#e11d48]">{fieldErrors.password}</p>
            {/if}
          </div>

          <div class="flex flex-col gap-1.5">
            <label for="register-confirm-password" class="text-[13px] font-semibold text-[#1e293b]">
              Confirmar senha
            </label>
            <PasswordInput
              id="register-confirm-password"
              autocomplete="new-password"
              invalid={Boolean(fieldErrors.confirmPassword)}
              bind:value={confirmPassword}
              oninput={() => clearFieldError('confirmPassword')}
              placeholder="Repita a senha"
            />
            {#if fieldErrors.confirmPassword}
              <p class="text-[12px] leading-[16px] text-[#e11d48]">{fieldErrors.confirmPassword}</p>
            {/if}
          </div>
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
          {loading ? 'Criando conta...' : 'Criar conta →'}
        </button>
      </form>

      <div class="mt-6 pt-5 border-t border-[#f1f5f9] text-center text-[13px] text-[#64748b]">
        Já possui conta?
        <a href="#/login" class="font-semibold text-[#2563eb] hover:text-[#1d4ed8] ml-1">
          Entrar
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
