import { type TranslationKey } from '@lelelolo/i18n';
import { z } from 'zod';
import { minorToPlain, parseMoney } from './money';

// Options on an item (migration 0112): groups of choices, each choice with its own extra price in the currency of the item.
export const optionPicks = ['one', 'several'] as const;
export type OptionPick = (typeof optionPicks)[number];
export const MAX_OPTION_GROUPS = 10;
export const MAX_OPTION_CHOICES = 30;
export const OptionChoiceSchema = z.object({ id: z.string().uuid().optional(), title: z.string().trim().min(1).max(60), extraMinor: z.number().int().nonnegative(), available: z.boolean() });
export const OptionGroupSchema = z.object({ id: z.string().uuid().optional(), title: z.string().trim().min(1).max(60), pick: z.enum(optionPicks), choices: z.array(OptionChoiceSchema).min(1).max(MAX_OPTION_CHOICES) });
export type OptionGroup = z.infer<typeof OptionGroupSchema>;

/** The columns to read with an item, and the rows they come back as. */
export const OPTION_COLUMNS = 'offer_option_groups(id, title, pick, sort, offer_option_choices(id, title, extra_minor, available, sort))';
export const OptionRowsSchema = z.array(z.object({
  id: z.string().uuid(), title: z.string(), pick: z.enum(optionPicks), sort: z.number().int(),
  offer_option_choices: z.array(z.object({ id: z.string().uuid(), title: z.string(), extra_minor: z.number().int(), available: z.boolean(), sort: z.number().int() })),
}));
const bySort = (a: { sort: number }, b: { sort: number }): number => a.sort - b.sort;
export const toOptionGroups = (rows: z.infer<typeof OptionRowsSchema> | undefined): OptionGroup[] =>
  [...(rows ?? [])].sort(bySort).map((g) => ({ id: g.id, title: g.title, pick: g.pick, choices: [...g.offer_option_choices].sort(bySort).map((c) => ({ id: c.id, title: c.title, extraMinor: c.extra_minor, available: c.available })) }));
/** What save_offer expects. */
export const optionsPayload = (groups: readonly OptionGroup[]) => groups.map((g) => ({ title: g.title, pick: g.pick, choices: g.choices.map((c) => ({ title: c.title, extraMinor: c.extraMinor, available: c.available })) }));

// ----- The vendor's form, as typed -----
export type ChoiceDraft = { title: string; extra: string; available: boolean };
export type GroupDraft = { title: string; pick: OptionPick; choices: readonly ChoiceDraft[] };
export const emptyChoice: ChoiceDraft = { title: '', extra: '', available: true };
export const emptyGroup: GroupDraft = { title: '', pick: 'one', choices: [emptyChoice, emptyChoice] };
/** `keepPrices` false: the shop's currency changed, so the old extra prices are never offered as the new ones. */
export const toGroupDrafts = (groups: readonly OptionGroup[], currency: string | null, keepPrices = true): GroupDraft[] =>
  groups.map((g) => ({ title: g.title, pick: g.pick, choices: g.choices.map((c) => ({ title: c.title, extra: c.extraMinor === 0 || !keepPrices ? '' : minorToPlain(c.extraMinor, currency), available: c.available })) }));
export const readGroupDrafts = (drafts: readonly GroupDraft[], currency: string | null): { ok: true; groups: OptionGroup[] } | { ok: false; problem: TranslationKey } => {
  const groups: OptionGroup[] = [];
  for (const d of drafts) {
    if (d.title.trim() === '') return { ok: false, problem: 'opt.err.groupName' };
    const filled = d.choices.filter((c) => c.title.trim() !== '' || c.extra.trim() !== ''); // an empty line is simply not used
    if (filled.length === 0) return { ok: false, problem: 'opt.err.choices' };
    const choices: OptionGroup['choices'] = [];
    for (const c of filled) {
      if (c.title.trim() === '') return { ok: false, problem: 'opt.err.choiceName' };
      const extra = c.extra.trim() === '' ? 0 : parseMoney(c.extra, currency);
      if (extra === null) return { ok: false, problem: 'field.err.money' };
      choices.push({ title: c.title.trim(), extraMinor: extra, available: c.available });
    }
    if (d.pick === 'one' && !choices.some((c) => c.available)) return { ok: false, problem: 'opt.err.oneAvailable' };
    groups.push({ title: d.title.trim(), pick: d.pick, choices });
  }
  return { ok: true, groups };
};

// ----- The customer's cart -----
/** One line of the cart: an item with what was picked. The same item with other choices is another line. */
export type CartLine = { key: string; offerId: string; choiceIds: readonly string[]; quantity: number };
export const cartKey = (offerId: string, choiceIds: readonly string[]): string => [offerId, ...[...choiceIds].sort()].join('|');
/** Sets the quantity of one line; zero removes it. */
export const withQuantity = (cart: readonly CartLine[], offerId: string, choiceIds: readonly string[], quantity: number): CartLine[] => {
  const key = cartKey(offerId, choiceIds);
  const n = Math.max(0, Math.min(99, quantity));
  if (n === 0) return cart.filter((l) => l.key !== key);
  return cart.some((l) => l.key === key) ? cart.map((l) => (l.key === key ? { ...l, quantity: n } : l)) : [...cart, { key, offerId, choiceIds: [...choiceIds], quantity: n }];
};
export const quantityOf = (cart: readonly CartLine[], offerId: string, choiceIds: readonly string[] = []): number => cart.find((l) => l.key === cartKey(offerId, choiceIds))?.quantity ?? 0;
/** Picks a choice: "one" replaces the earlier choice of the group, "several" switches it on or off. */
export const pickChoice = (group: OptionGroup, choiceId: string, picked: readonly string[]): string[] => {
  if (group.pick === 'several') return picked.includes(choiceId) ? picked.filter((x) => x !== choiceId) : [...picked, choiceId];
  return [...picked.filter((x) => !group.choices.some((c) => c.id === x)), choiceId];
};
/** Every "pick one" group has its choice. The server checks the same. */
export const choicesComplete = (groups: readonly OptionGroup[], picked: readonly string[]): boolean =>
  groups.every((g) => g.pick === 'several' || g.choices.filter((c) => c.id !== undefined && picked.includes(c.id)).length === 1);
const chosenOf = (groups: readonly OptionGroup[], picked: readonly string[]) => groups.flatMap((g) => g.choices.filter((c) => c.id !== undefined && picked.includes(c.id)));
export const extrasMinor = (groups: readonly OptionGroup[], picked: readonly string[]): number => chosenOf(groups, picked).reduce((sum, c) => sum + c.extraMinor, 0);
export const choiceTitles = (groups: readonly OptionGroup[], picked: readonly string[]): string => chosenOf(groups, picked).map((c) => c.title).join(', ');
