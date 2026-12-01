<script module lang="ts">
export function isoToBrDate(iso: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec((iso ?? '').trim());
  if (!match) return iso ?? '';
  return `${match[3]}/${match[2]}/${match[1]}`;
}

export function parseBrDateToIso(brDate: string): { iso: string | null; error?: string } {
  const cleaned = brDate.trim();
  if (!cleaned) {
    return { iso: null, error: 'Informe sua data de nascimento.' };
  }

  const match = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(cleaned);
  if (!match) {
    return { iso: null, error: 'Use o formato dd/mm/aaaa (ex.: 15/08/2000).' };
  }

  const day = Number(match[1]);
  const month = Number(match[2]);
  const year = Number(match[3]);
  const currentYear = new Date().getFullYear();

  if (year < 1900 || year > currentYear) {
    return { iso: null, error: `Informe um ano válido entre 1900 e ${currentYear}.` };
  }
  if (month < 1 || month > 12) {
    return { iso: null, error: 'Mês inválido. Informe um valor entre 01 e 12.' };
  }

  const dateObj = new Date(year, month - 1, day);
  const isRealDate =
    dateObj.getFullYear() === year &&
    dateObj.getMonth() === month - 1 &&
    dateObj.getDate() === day;

  if (!isRealDate) {
    return { iso: null, error: 'Data inexistente no calendário.' };
  }

  if (dateObj > new Date()) {
    return { iso: null, error: 'A data de nascimento não pode ser futura.' };
  }

  return {
    iso: `${match[3]}-${match[2]}-${match[1]}`
  };
}
</script>

<script lang="ts">
interface Props {
  id: string;
  value: string;
  invalid?: boolean;
  oninput?: () => void;
}

let { id, value = $bindable(''), invalid = false, oninput }: Props = $props();

function formatBrMask(raw: string): string {
  const digits = raw.replace(/\D/g, '').slice(0, 8);
  if (digits.length <= 2) return digits;
  if (digits.length <= 4) return `${digits.slice(0, 2)}/${digits.slice(2)}`;
  return `${digits.slice(0, 2)}/${digits.slice(2, 4)}/${digits.slice(4)}`;
}

function handleInput(event: Event) {
  const target = event.currentTarget as HTMLInputElement;
  const formatted = formatBrMask(target.value);
  value = formatted;
  target.value = formatted;
  oninput?.();
}
</script>

<input
  {id}
  type="text"
  inputmode="numeric"
  autocomplete="bday"
  maxlength={10}
  placeholder="dd/mm/aaaa"
  aria-invalid={invalid}
  {value}
  oninput={handleInput}
  class="w-full bg-white border rounded-[12px] px-3.5 py-2.5 text-[14px] leading-[20px] text-[#0f172a] placeholder:text-[#94a3b8] focus:outline-none focus:ring-2 {invalid
    ? 'border-[#e11d48] focus:border-[#e11d48] focus:ring-[#e11d48]/20'
    : 'border-[#cbd5e1] focus:border-[#2563eb] focus:ring-[#2563eb]/20'}"
/>
