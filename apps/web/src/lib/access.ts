export type Role = 'master' | 'franchise' | 'vendor' | 'customer' | 'driver' | 'affiliate' | 'shop_staff';
/** master: the Master only. franchise: franchise pages (the Master opens them too). staff: pages every staff member has for themselves (Theme). */
export type Area = 'master' | 'franchise' | 'staff';

/** Who may open which part of the website. The database enforces the same rules; this only picks pages and hides links. */
export const canOpen = (role: Role | null, area: Area): boolean => (area === 'master' ? role === 'master' : role === 'master' || role === 'franchise');

/** Where a person lands after signing in, or null when this website has nothing for them. */
export const homeFor = (role: Role | null): string | null => {
  if (role === 'master') return '/admin';
  if (role === 'franchise') return '/franchise';
  return null;
};

/** "081 234 5678" or "+66812345678" becomes E.164 (+66812345678) for Thailand. Null when it cannot be read. */
export const toE164 = (input: string, dialCode = '66'): string | null => {
  const raw = input.replace(/[\s()-]/g, '');
  if (/^\+\d{8,15}$/.test(raw)) return raw;
  if (/^0\d{8,10}$/.test(raw)) return `+${dialCode}${raw.slice(1)}`;
  return null;
};

export const bpsToPercent = (bps: number): string => `${(bps / 100).toFixed(bps % 100 === 0 ? 0 : 2)}%`;
/** "7.5" or "7,5" percent to basis points; null when not a number from 0 to 20. */
export const percentToBps = (input: string): number | null => {
  const n = Number(input.trim().replace(',', '.'));
  if (!Number.isFinite(n) || input.trim() === '' || n < 0 || n > 20) return null;
  return Math.round(n * 100);
};
