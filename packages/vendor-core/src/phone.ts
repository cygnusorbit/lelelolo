/** Normalises a phone number to E.164 (+66812345678). Returns null when it cannot be a real number. */
export const toE164 = (input: string, defaultCountryCode = '66'): string | null => {
  const trimmed = input.trim();
  const hasPlus = trimmed.startsWith('+');
  const digits = trimmed.replace(/\D/g, '');
  if (digits.length === 0) return null;
  let full: string;
  if (hasPlus) full = digits;
  else if (digits.startsWith('00')) full = digits.slice(2);
  else if (digits.startsWith('0')) full = defaultCountryCode + digits.slice(1);
  else if (digits.startsWith(defaultCountryCode)) full = digits;
  else full = defaultCountryCode + digits;
  return full.length >= 8 && full.length <= 15 ? `+${full}` : null;
};

export const isValidOtp = (code: string): boolean => /^\d{6}$/.test(code.trim());
