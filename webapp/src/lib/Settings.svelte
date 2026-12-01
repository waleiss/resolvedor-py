<script lang="ts">
import { replace } from 'svelte-spa-router';
import { authStore } from './authStore';
import TutorHeader from './TutorHeader.svelte';
import PasswordInput from './PasswordInput.svelte';
import DateInputBR, { isoToBrDate, parseBrDateToIso } from './DateInputBR.svelte';

interface ProfileFieldErrors {
  name?: string;
  email?: string;
  birthDate?: string;
}

interface PasswordFieldErrors {
  currentPassword?: string;
  newPassword?: string;
  confirmNewPassword?: string;
}

let name = $state('');
let email = $state('');
let birthDate = $state('');

let profileSaving = $state(false);
let profileError = $state<string | null>(null);
let profileSuccess = $state<string | null>(null);
let profileFieldErrors = $state<ProfileFieldErrors>({});

let currentPassword = $state('');
let newPassword = $state('');
let confirmNewPassword = $state('');

let passwordSaving = $state(false);
let passwordError = $state<string | null>(null);
let passwordSuccess = $state<string | null>(null);
let passwordFieldErrors = $state<PasswordFieldErrors>({});

let hydratedUserId = $state<string | null>(null);

$effect(() => {
  const user = $authStore;
  if (user && user.id !== hydratedUserId) {
    hydratedUserId = user.id;
    name = user.name;
    email = user.email;
    birthDate = isoToBrDate(user.birthDate);
  }
});

const userInitials = $derived.by(() => {
  const fullName = ($authStore?.name ?? '').trim();
  if (!fullName) return 'E';
  const parts = fullName.split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
});

function clearProfileFieldError(field: keyof ProfileFieldErrors) {
  if (profileFieldErrors[field]) {
    profileFieldErrors = { ...profileFieldErrors, [field]: undefined };
  }
  profileError = null;
  profileSuccess = null;
}

function clearPasswordFieldError(field: keyof PasswordFieldErrors) {
  if (passwordFieldErrors[field]) {
    passwordFieldErrors = { ...passwordFieldErrors, [field]: undefined };
  }
  passwordError = null;
  passwordSuccess = null;
}

async function handleProfileSubmit(event: SubmitEvent) {
  event.preventDefault();
  profileError = null;
  profileSuccess = null;

  const nextErrors: ProfileFieldErrors = {};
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

  profileFieldErrors = nextErrors;
  if (Object.keys(nextErrors).length > 0 || !parsedDate.iso) {
    return;
  }

  profileSaving = true;
  try {
    const result = await authStore.updateProfile({
      name: trimmedName,
      email: trimmedEmail,
      birthDate: parsedDate.iso
    });

    if (!result.ok) {
      profileError = result.error ?? 'Erro ao atualizar os dados.';
      return;
    }

    profileSuccess = 'Dados pessoais atualizados com sucesso.';
  } finally {
    profileSaving = false;
  }
}

async function handlePasswordSubmit(event: SubmitEvent) {
  event.preventDefault();
  passwordError = null;
  passwordSuccess = null;

  const nextErrors: PasswordFieldErrors = {};

  if (!currentPassword) {
    nextErrors.currentPassword = 'Informe sua senha atual.';
  }
  if (!newPassword) {
    nextErrors.newPassword = 'Informe a nova senha.';
  } else if (newPassword.length < 6) {
    nextErrors.newPassword = 'A nova senha deve ter pelo menos 6 caracteres.';
  }
  if (!confirmNewPassword) {
    nextErrors.confirmNewPassword = 'Confirme a nova senha.';
  } else if (newPassword !== confirmNewPassword) {
    nextErrors.confirmNewPassword = 'As senhas não coincidem.';
  }

  passwordFieldErrors = nextErrors;
  if (Object.keys(nextErrors).length > 0) {
    return;
  }

  passwordSaving = true;
  try {
    const result = await authStore.changePassword({
      currentPassword,
      newPassword
    });

    if (!result.ok) {
      passwordError = result.error ?? 'Erro ao alterar a senha.';
      return;
    }

    currentPassword = '';
    newPassword = '';
    confirmNewPassword = '';
    passwordSuccess = 'Senha atualizada com sucesso.';
  } finally {
    passwordSaving = false;
  }
}

function handleLogout() {
  authStore.logout();
  replace('/login');
}
</script>

<div class="tutor-settings flex-1 w-full flex flex-col bg-[#f8fafc] text-[#0f172a]">
  <TutorHeader />

  <main class="flex-1 flex flex-col items-center px-4 sm:px-8 py-8 pb-12">
    <div class="w-full max-w-[768px] flex flex-col gap-6">
      <!-- Voltar -->
      <div class="flex items-center justify-between gap-2">
        <a
          href="#/"
          class="inline-flex items-center gap-1.5 text-[12px] leading-[16px] font-medium text-[#64748b] hover:text-[#0f172a] transition-colors"
        >
          <span aria-hidden="true">←</span>
          <span>Voltar ao início</span>
        </a>
      </div>

      <!-- Cabeçalho do perfil -->
      <section
        aria-label="Resumo da conta"
        class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_1px_rgba(0,0,0,0.05)] p-6 flex flex-wrap items-center justify-between gap-4"
      >
        <div class="flex items-center gap-3.5 min-w-0">
          <div
            class="bg-[#eff6ff] border border-[#bfdbfe] rounded-[14px] size-[48px] flex items-center justify-center font-bold text-[16px] text-[#1d4ed8] shrink-0"
            aria-hidden="true"
          >
            {userInitials}
          </div>
          <div class="min-w-0">
            <h1 class="font-bold text-[22px] leading-[28px] text-[#0f172a]">
              Configurações da Conta
            </h1>
            <p class="text-[13px] leading-[18px] text-[#64748b] truncate">
              {$authStore?.name ?? 'Estudante'} • {$authStore?.email ?? ''}
            </p>
          </div>
        </div>

        <button
          type="button"
          onclick={handleLogout}
          class="bg-[#fff1f2] hover:bg-[#ffe4e6] border border-[#fecdd3] px-4 py-2 rounded-[12px] text-[13px] font-semibold text-[#be123c] transition-colors cursor-pointer"
        >
          Sair da conta
        </button>
      </section>

      <!-- Card 1: Dados Pessoais -->
      <section
        aria-label="Dados pessoais"
        class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_2px_rgba(0,0,0,0.05)] overflow-hidden"
      >
        <div class="bg-[#f8fafc]/70 border-b border-[#e2e8f0] px-6 py-4">
          <h2 class="font-bold text-[16px] leading-[24px] text-[#1e293b]">Dados Pessoais</h2>
          <p class="text-[12px] leading-[16px] text-[#64748b]">
            Atualize seu nome, e-mail e data de nascimento.
          </p>
        </div>

        <form onsubmit={handleProfileSubmit} novalidate class="p-6 flex flex-col gap-4">
          <div class="flex flex-col gap-1.5">
            <label for="settings-name" class="text-[13px] font-semibold text-[#1e293b]">
              Nome completo
            </label>
            <input
              id="settings-name"
              type="text"
              autocomplete="name"
              aria-invalid={Boolean(profileFieldErrors.name)}
              bind:value={name}
              oninput={() => clearProfileFieldError('name')}
              class="w-full bg-white border rounded-[12px] px-3.5 py-2.5 text-[14px] leading-[20px] text-[#0f172a] focus:outline-none focus:ring-2 {profileFieldErrors.name
                ? 'border-[#e11d48] focus:border-[#e11d48] focus:ring-[#e11d48]/20'
                : 'border-[#cbd5e1] focus:border-[#2563eb] focus:ring-[#2563eb]/20'}"
            />
            {#if profileFieldErrors.name}
              <p class="text-[12px] leading-[16px] text-[#e11d48]">{profileFieldErrors.name}</p>
            {/if}
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div class="flex flex-col gap-1.5">
              <label for="settings-email" class="text-[13px] font-semibold text-[#1e293b]">
                E-mail
              </label>
              <input
                id="settings-email"
                type="email"
                autocomplete="email"
                aria-invalid={Boolean(profileFieldErrors.email)}
                bind:value={email}
                oninput={() => clearProfileFieldError('email')}
                class="w-full bg-white border rounded-[12px] px-3.5 py-2.5 text-[14px] leading-[20px] text-[#0f172a] focus:outline-none focus:ring-2 {profileFieldErrors.email
                  ? 'border-[#e11d48] focus:border-[#e11d48] focus:ring-[#e11d48]/20'
                  : 'border-[#cbd5e1] focus:border-[#2563eb] focus:ring-[#2563eb]/20'}"
              />
              {#if profileFieldErrors.email}
                <p class="text-[12px] leading-[16px] text-[#e11d48]">{profileFieldErrors.email}</p>
              {/if}
            </div>

            <div class="flex flex-col gap-1.5">
              <label for="settings-birthdate" class="text-[13px] font-semibold text-[#1e293b]">
                Data de nascimento
              </label>
              <DateInputBR
                id="settings-birthdate"
                bind:value={birthDate}
                invalid={Boolean(profileFieldErrors.birthDate)}
                oninput={() => clearProfileFieldError('birthDate')}
              />
              {#if profileFieldErrors.birthDate}
                <p class="text-[12px] leading-[16px] text-[#e11d48]">
                  {profileFieldErrors.birthDate}
                </p>
              {/if}
            </div>
          </div>

          {#if profileError}
            <div
              role="alert"
              class="bg-[#fef2f2] border border-[#fecaca] rounded-[10px] px-3.5 py-2.5 text-[12px] text-[#b91c1c]"
            >
              {profileError}
            </div>
          {/if}

          {#if profileSuccess}
            <div
              role="status"
              class="bg-[#ecfdf5] border border-[#a7f3d0] rounded-[10px] px-3.5 py-2.5 text-[12px] text-[#047857]"
            >
              {profileSuccess}
            </div>
          {/if}

          <div class="flex justify-end pt-1">
            <button
              type="submit"
              disabled={profileSaving}
              class="bg-[#2563eb] hover:bg-[#1d4ed8] disabled:opacity-60 shadow-[0_1px_1px_rgba(0,0,0,0.05)] px-5 py-2.5 rounded-[12px] font-semibold text-[14px] leading-[20px] text-white transition-colors cursor-pointer"
            >
              {profileSaving ? 'Salvando...' : 'Salvar alterações'}
            </button>
          </div>
        </form>
      </section>

      <!-- Card 2: Alterar Senha -->
      <section
        aria-label="Alterar senha"
        class="bg-white border border-[#e2e8f0] rounded-[16px] shadow-[0px_1px_2px_rgba(0,0,0,0.05)] overflow-hidden"
      >
        <div class="bg-[#f8fafc]/70 border-b border-[#e2e8f0] px-6 py-4">
          <h2 class="font-bold text-[16px] leading-[24px] text-[#1e293b]">Alterar Senha</h2>
          <p class="text-[12px] leading-[16px] text-[#64748b]">
            Informe sua senha atual para definir uma nova senha de acesso.
          </p>
        </div>

        <form onsubmit={handlePasswordSubmit} novalidate class="p-6 flex flex-col gap-4">
          <div class="flex flex-col gap-1.5">
            <label for="settings-current-password" class="text-[13px] font-semibold text-[#1e293b]">
              Senha atual
            </label>
            <PasswordInput
              id="settings-current-password"
              autocomplete="current-password"
              invalid={Boolean(passwordFieldErrors.currentPassword)}
              bind:value={currentPassword}
              oninput={() => clearPasswordFieldError('currentPassword')}
              placeholder="Digite sua senha atual"
            />
            {#if passwordFieldErrors.currentPassword}
              <p class="text-[12px] leading-[16px] text-[#e11d48]">
                {passwordFieldErrors.currentPassword}
              </p>
            {/if}
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div class="flex flex-col gap-1.5">
              <label for="settings-new-password" class="text-[13px] font-semibold text-[#1e293b]">
                Nova senha
              </label>
              <PasswordInput
                id="settings-new-password"
                autocomplete="new-password"
                invalid={Boolean(passwordFieldErrors.newPassword)}
                bind:value={newPassword}
                oninput={() => clearPasswordFieldError('newPassword')}
                placeholder="Mínimo 6 caracteres"
              />
              {#if passwordFieldErrors.newPassword}
                <p class="text-[12px] leading-[16px] text-[#e11d48]">
                  {passwordFieldErrors.newPassword}
                </p>
              {/if}
            </div>

            <div class="flex flex-col gap-1.5">
              <label for="settings-confirm-password" class="text-[13px] font-semibold text-[#1e293b]">
                Confirmar nova senha
              </label>
              <PasswordInput
                id="settings-confirm-password"
                autocomplete="new-password"
                invalid={Boolean(passwordFieldErrors.confirmNewPassword)}
                bind:value={confirmNewPassword}
                oninput={() => clearPasswordFieldError('confirmNewPassword')}
                placeholder="Repita a nova senha"
              />
              {#if passwordFieldErrors.confirmNewPassword}
                <p class="text-[12px] leading-[16px] text-[#e11d48]">
                  {passwordFieldErrors.confirmNewPassword}
                </p>
              {/if}
            </div>
          </div>

          {#if passwordError}
            <div
              role="alert"
              class="bg-[#fef2f2] border border-[#fecaca] rounded-[10px] px-3.5 py-2.5 text-[12px] text-[#b91c1c]"
            >
              {passwordError}
            </div>
          {/if}

          {#if passwordSuccess}
            <div
              role="status"
              class="bg-[#ecfdf5] border border-[#a7f3d0] rounded-[10px] px-3.5 py-2.5 text-[12px] text-[#047857]"
            >
              {passwordSuccess}
            </div>
          {/if}

          <div class="flex justify-end pt-1">
            <button
              type="submit"
              disabled={passwordSaving}
              class="bg-[#2563eb] hover:bg-[#1d4ed8] disabled:opacity-60 shadow-[0_1px_1px_rgba(0,0,0,0.05)] px-5 py-2.5 rounded-[12px] font-semibold text-[14px] leading-[20px] text-white transition-colors cursor-pointer"
            >
              {passwordSaving ? 'Atualizando...' : 'Atualizar senha'}
            </button>
          </div>
        </form>
      </section>
    </div>
  </main>
</div>

<style>
  .tutor-settings {
    font-family: 'Inter', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  }
</style>
