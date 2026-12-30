import { translate, type TranslationKey } from '@lelelolo/i18n';
import { z } from 'zod';
import { formatMoney, minorToPlain, parseMoney } from './money';

// Delivery fee and Minimum order (migration 0112). The server works out every fee; this only reads, checks and shows.
export const deliveryModes = ['fixed', 'distance'] as const;
export type DeliveryMode = (typeof deliveryModes)[number];

/** feeMinor is the Fixed fee, or the starting price of By distance. Amounts are in `currency`. */
export type DeliverySettings = { currency: string; mode: DeliveryMode; feeMinor: number; perKmMinor: number; freeOverMinor: number | null; limitM: number | null; minOrderMinor: number };
export const DeliveryRowSchema = z.object({
  currency: z.string().length(3), mode: z.enum(deliveryModes), fee_minor: z.number().int(), per_km_minor: z.number().int(),
  free_over_minor: z.number().int().nullable(), limit_m: z.number().int().nullable(), min_order_minor: z.number().int(),
});
export const toDeliverySettings = (r: z.infer<typeof DeliveryRowSchema>): DeliverySettings => ({
  currency: r.currency, mode: r.mode, feeMinor: r.fee_minor, perKmMinor: r.per_km_minor, freeOverMinor: r.free_over_minor, limitM: r.limit_m, minOrderMinor: r.min_order_minor,
});

/** The form, as typed. An empty box means "none" (or a fee of zero). */
export type DeliveryDraft = { mode: DeliveryMode; fee: string; perKm: string; freeOver: string; limitKm: string; minOrder: string };
export const emptyDeliveryDraft: DeliveryDraft = { mode: 'fixed', fee: '', perKm: '', freeOver: '', limitKm: '', minOrder: '' };
export const LIMIT_KM_MAX = 200;
/** Settings typed in another currency are never offered as the new amounts: only the kind of fee and the distance stay. */
export const toDeliveryDraft = (s: DeliverySettings | null, currency: string): DeliveryDraft => {
  if (s === null) return emptyDeliveryDraft;
  const same = s.currency === currency;
  const amount = (minor: number | null): string => (!same || minor === null || minor === 0 ? '' : minorToPlain(minor, currency));
  return { mode: s.mode, fee: amount(s.feeMinor), perKm: amount(s.perKmMinor), freeOver: amount(s.freeOverMinor), limitKm: s.limitM === null ? '' : String(s.limitM / 1000), minOrder: amount(s.minOrderMinor) };
};
export const readDeliveryDraft = (d: DeliveryDraft, currency: string): { ok: true; settings: DeliverySettings } | { ok: false; problem: TranslationKey } => {
  const read = (text: string): number | null => (text.trim() === '' ? 0 : parseMoney(text, currency));
  const [fee, perKm, freeOver, minOrder] = [read(d.fee), d.mode === 'distance' ? read(d.perKm) : 0, read(d.freeOver), read(d.minOrder)];
  if (fee === null || perKm === null || freeOver === null || minOrder === null) return { ok: false, problem: 'field.err.money' };
  const km = d.limitKm.trim() === '' ? null : Number(d.limitKm);
  if (km !== null && !(km >= 0.1 && km <= LIMIT_KM_MAX)) return { ok: false, problem: 'dlv.err.limit' };
  return { ok: true, settings: { currency, mode: d.mode, feeMinor: fee, perKmMinor: perKm, freeOverMinor: freeOver === 0 ? null : freeOver, limitM: km === null ? null : Math.round(km * 1000), minOrderMinor: minOrder } };
};
/** What set_shop_delivery and set_franchise_delivery expect. */
export const deliveryPayload = (s: DeliverySettings) => ({ currency: s.currency, mode: s.mode, feeMinor: s.feeMinor, perKmMinor: s.perKmMinor, freeOverMinor: s.freeOverMinor, limitM: s.limitM, minOrderMinor: s.minOrderMinor });

/** The parts of a shop's delivery in plain words, for the shop page: the fee, then what else applies. */
export const deliveryFacts = (s: DeliverySettings): string[] => {
  const money = (minor: number): string => formatMoney(minor, s.currency);
  const fee = s.mode === 'distance' ? translate('dlv.fact.distance', { start: money(s.feeMinor), km: money(s.perKmMinor) }) : s.feeMinor === 0 ? translate('dlv.fact.free') : translate('dlv.fact.fixed', { amount: money(s.feeMinor) });
  return [fee, ...(s.freeOverMinor !== null ? [translate('dlv.fact.freeOver', { amount: money(s.freeOverMinor) })] : []),
    ...(s.limitM !== null ? [translate('dlv.fact.limit', { km: s.limitM / 1000 })] : []), ...(s.minOrderMinor > 0 ? [translate('dlv.fact.min', { amount: money(s.minOrderMinor) })] : [])];
};

/** The server's answer for one order. feeMinor is null while the place is unknown. */
export const DeliveryQuoteSchema = z.object({
  status: z.enum(['ok', 'share_location', 'too_far', 'below_minimum', 'unavailable']), currency: z.string().length(3),
  fee_minor: z.number().int().nullable().optional(), min_order_minor: z.number().int().optional(), limit_m: z.number().int().nullable().optional(),
});
export type DeliveryQuote = { status: z.infer<typeof DeliveryQuoteSchema>['status']; currency: string; feeMinor: number | null; minOrderMinor: number; limitM: number | null };
export const toDeliveryQuote = (r: z.infer<typeof DeliveryQuoteSchema>): DeliveryQuote => ({ status: r.status, currency: r.currency, feeMinor: r.fee_minor ?? null, minOrderMinor: r.min_order_minor ?? 0, limitM: r.limit_m ?? null });
/** Why delivery cannot be ordered right now, or null when it can. */
export const deliveryProblem = (q: DeliveryQuote): string | null => {
  switch (q.status) {
    case 'ok': return null;
    case 'share_location': return translate('err.dlvLocation');
    case 'too_far': return translate('err.dlvTooFar');
    case 'below_minimum': return translate('dlv.belowMin', { amount: formatMoney(q.minOrderMinor, q.currency) });
    case 'unavailable': return translate('err.dlvUnavailable');
  }
};
