/** Parses a baht amount typed by a person ("350", "350.5", "1,200.00") into satang without float errors. */
export const bahtToMinor = (input: string): number | null => {
  const cleaned = input.replace(/[,\s฿]/g, '');
  const m = /^(\d+)(?:\.(\d{1,2}))?$/.exec(cleaned);
  if (!m) return null;
  const whole = Number(m[1]);
  const frac = Number((m[2] ?? '').padEnd(2, '0'));
  const minor = whole * 100 + frac;
  return Number.isSafeInteger(minor) ? minor : null;
};

export const minorToBaht = (minor: number): string => (minor / 100).toLocaleString('en-US', { minimumFractionDigits: minor % 100 === 0 ? 0 : 2, maximumFractionDigits: 2 });
