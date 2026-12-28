import { z } from 'zod';

/** Invitation campaigns (Phase 20A, migration 0025). The rules here mirror the database so mistakes are caught before the request. */
export type CampaignChannel = 'sms' | 'line' | 'email';
export const CAMPAIGN_CHANNELS: readonly CampaignChannel[] = ['sms', 'line', 'email'];
export const MAX_CAMPAIGN_NAME = 80;
export const MAX_ROWS_PER_UPLOAD = 500;
export const MAX_CONSENT_SOURCE = 100;
export const MIN_CONSENT_SOURCE = 3;
export const INVITE_TOKEN = /^[0-9a-f]{16}$/;

/** Same result as app.normalize_contact in the database: one form per person, null when the contact cannot be used. */
export const normalizeContact = (channel: CampaignChannel, raw: string): string | null => {
  const s = raw.trim();
  if (channel === 'sms') {
    let d = s.replace(/[^0-9]/g, '');
    if (d === '') return null;
    if (!s.startsWith('+')) {
      if (d.startsWith('00')) d = d.slice(2);
      else if (d.startsWith('0')) d = `66${d.slice(1)}`;
      else if (!d.startsWith('66')) d = `66${d}`;
    }
    return d.length >= 8 && d.length <= 15 ? `+${d}` : null;
  }
  if (channel === 'email') {
    const e = s.toLowerCase();
    return e.length <= 120 && /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(e) ? e : null;
  }
  return /^@?[A-Za-z0-9._-]{3,60}$/.test(s) ? s.replace(/^@/, '').toLowerCase() : null;
};

export type CsvPerson = { name: string; contact: string };
export type CsvProblem = { line: number; text: string };
export type ParsedPeople = { people: CsvPerson[]; problems: CsvProblem[] };

const splitLine = (line: string): string[] => {
  const cells: string[] = [];
  let cell = '';
  let quoted = false;
  for (let i = 0; i < line.length; i += 1) {
    const ch = line.charAt(i);
    if (quoted) {
      if (ch === '"' && line.charAt(i + 1) === '"') { cell += '"'; i += 1; } else if (ch === '"') quoted = false; else cell += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === ',' || ch === ';' || ch === '\t') { cells.push(cell); cell = ''; } else cell += ch;
  }
  cells.push(cell);
  return cells.map((c) => c.trim());
};

/** Reads pasted text or a CSV file: "name, contact" per line (a lone contact is fine). A header row is skipped. */
export const parsePeople = (channel: CampaignChannel, text: string): ParsedPeople => {
  const people: CsvPerson[] = [];
  const problems: CsvProblem[] = [];
  text.split(/\r?\n/).forEach((raw, i) => {
    if (raw.trim() === '') return;
    const cells = splitLine(raw);
    const [first = '', second] = cells;
    const name = second === undefined ? '' : first;
    const contact = second === undefined ? first : second;
    if (i === 0 && /^(contact|phone|mobile|email|line)$/i.test(contact) && people.length === 0) return;
    if (normalizeContact(channel, contact) === null) { problems.push({ line: i + 1, text: raw.trim().slice(0, 60) }); return; }
    people.push({ name: name.slice(0, MAX_CAMPAIGN_NAME), contact });
  });
  return { people, problems };
};

/** Splits a long list into the batches the database accepts. */
export const batchPeople = (people: readonly CsvPerson[], size = MAX_ROWS_PER_UPLOAD): CsvPerson[][] => {
  const out: CsvPerson[][] = [];
  for (let i = 0; i < people.length; i += size) out.push(people.slice(i, i + size));
  return out;
};

export type CampaignDraft = { name: string; channel: CampaignChannel; language: string; template: string; sendAt: string };
export type CampaignProblem = 'name' | 'template';
export const MAX_CAMPAIGN_TEMPLATE = 400;

export const parseCampaignDraft = (d: CampaignDraft): { ok: true; args: { p_name: string; p_channel: CampaignChannel; p_language: string; p_template: string | null; p_send_at: string | null } } | { ok: false; problem: CampaignProblem } => {
  const name = d.name.trim();
  if (name === '' || name.length > MAX_CAMPAIGN_NAME) return { ok: false, problem: 'name' };
  if (d.template.trim().length > MAX_CAMPAIGN_TEMPLATE) return { ok: false, problem: 'template' };
  const when = d.sendAt.trim() === '' ? null : new Date(d.sendAt);
  return { ok: true, args: { p_name: name, p_channel: d.channel, p_language: d.language, p_template: d.template.trim() === '' ? null : d.template.trim(), p_send_at: when && !Number.isNaN(when.getTime()) ? when.toISOString() : null } };
};

export const FunnelSchema = z.object({
  people: z.number(), invited: z.number(), opened: z.number(), scans: z.number(), signed_up: z.number(), approved: z.number(),
  first_job: z.number(), active_30_days: z.number(), opted_out: z.number(), waiting: z.number(),
});
export type Funnel = z.infer<typeof FunnelSchema>;

export const UploadResultSchema = z.object({ added: z.number(), invalid: z.number(), opted_out: z.number(), duplicate: z.number(), over_limit: z.number() });
export type UploadResult = z.infer<typeof UploadResultSchema>;
export const sumUploads = (list: readonly UploadResult[]): UploadResult =>
  list.reduce((a, r) => ({ added: a.added + r.added, invalid: a.invalid + r.invalid, opted_out: a.opted_out + r.opted_out, duplicate: a.duplicate + r.duplicate, over_limit: a.over_limit + r.over_limit }), { added: 0, invalid: 0, opted_out: 0, duplicate: 0, over_limit: 0 });

export const CampaignRowSchema = z.object({
  id: z.string(), franchise_id: z.string(), name: z.string(), channel: z.string(), language: z.string(), status: z.string(), send_at: z.string().nullable(), created_at: z.string(),
});
export type CampaignRow = z.infer<typeof CampaignRowSchema>;

export const QueuedMessageSchema = z.object({ id: z.string(), campaign_id: z.string(), step: z.string(), channel: z.string(), contact: z.string(), body: z.string(), due_at: z.string() });
export type QueuedMessage = z.infer<typeof QueuedMessageSchema>;

export const CampaignSettingsSchema = z.object({ link_base: z.string(), cap_per_30_days: z.number(), reminder_after_days: z.number(), nudge_after_days: z.number() });
export type CampaignSettings = z.infer<typeof CampaignSettingsSchema>;

export const InviteViewSchema = z.object({ valid: z.boolean(), language: z.string().optional(), brand: z.string().nullable().optional(), opted_out: z.boolean().optional(), texts: z.record(z.string()).optional() });
export const inviteTextKeys = ['page_title', 'page_body', 'open_app', 'open_app_note', 'stopped', 'stop_button'] as const;
export type InviteTexts = Record<(typeof inviteTextKeys)[number], string>;
/** English is the base text: shown when the database sends no text (an older database, or a language with none). */
export const inviteEnglishTexts = (sender: string): InviteTexts => ({
  page_title: `${sender} invites you to put your services online`,
  page_body: 'Customers near you find your shop on a map, chat, book and pay in the app. Open the partner app to get started.',
  open_app: 'Open the partner app',
  open_app_note: 'No app yet? Install the lelelolo partner app from your app store, then open this link again.',
  stopped: 'We will not message you again.',
  stop_button: 'Stop these messages',
});
export type InviteView = { valid: boolean; language: string; brand: string | null; optedOut: boolean; texts: InviteTexts };
export const toInviteView = (r: z.infer<typeof InviteViewSchema>): InviteView => {
  const base = inviteEnglishTexts(r.brand ?? 'lelelolo');
  const sent = r.texts ?? {};
  const texts = { ...base };
  for (const k of inviteTextKeys) { const v = sent[k]; if (typeof v === 'string' && v.trim() !== '') texts[k] = v; }
  return { valid: r.valid, language: r.language ?? 'en', brand: r.brand ?? null, optedOut: r.opted_out === true, texts };
};

/** The link inside a message and on a poster. */
export const inviteLink = (base: string, token: string): string => `${base.replace(/\/+$/, '')}/invite/${token}`;
/** Opens the partner app on the invite when it is installed (the app's own address scheme). */
export const partnerAppInviteUrl = (token: string): string => `lelelolo-partner://invite/${token}`;

/** Share of the people invited who reached each later stage, as whole percent (0 when nobody was invited). */
export const stagePercent = (part: number, whole: number): number => (whole <= 0 ? 0 : Math.round((part / whole) * 100));

const csvCell = (v: string): string => (/[",\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);
/** The "ready to send" queue as a CSV the franchise can paste into its own SMS, LINE or email tool. */
export const queueToCsv = (list: readonly QueuedMessage[]): string =>
  ['contact,step,message', ...list.map((m) => [m.contact, m.step, m.body].map(csvCell).join(','))].join('\n');

/** After this many failed tries the invitation is dropped, so a bad link is not retried forever. */
export const MAX_INVITE_TRIES = 20;

export type PendingInvite = { token: string; tries: number };

/** Reads the invitation a vendor's phone remembered (stored text), or null for anything that is not one. */
export const parsePendingInvite = (raw: string | null): PendingInvite | null => {
  if (!raw) return null;
  try {
    const v: unknown = JSON.parse(raw);
    if (typeof v !== 'object' || v === null) return null;
    const { token, tries } = v as { token?: unknown; tries?: unknown };
    return typeof token === 'string' && INVITE_TOKEN.test(token) && typeof tries === 'number' && tries >= 0 ? { token, tries } : null;
  } catch {
    return null;
  }
};

