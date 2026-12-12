import { z } from 'zod';

/** One franchise's brand as the apps show it (Phase 19). Only franchises on the White-label plan have one. */
export const BrandRowSchema = z.object({
  franchise_id: z.string(),
  display_name: z.string().nullable(),
  logo_path: z.string().nullable(),
  line_handle: z.string().nullable(),
});
export type BrandRow = z.infer<typeof BrandRowSchema>;

export type Brand = { franchiseId: string; displayName: string | null; logoPath: string | null; lineHandle: string | null };

export const toBrand = (r: BrandRow): Brand => ({ franchiseId: r.franchise_id, displayName: r.display_name, logoPath: r.logo_path, lineHandle: r.line_handle });

/** Link that opens a LINE Official Account chat. The handle is stored without the "@". */
export const lineChatUrl = (handle: string): string => `https://line.me/R/ti/p/@${handle.replace(/^@/, '')}`;

export const LINE_HANDLE = /^[A-Za-z0-9._-]{3,40}$/;
export const SUBDOMAIN = /^[a-z0-9][a-z0-9-]{1,28}[a-z0-9]$/;
export const RESERVED_SUBDOMAINS: readonly string[] = ['www', 'app', 'api', 'admin', 'mail', 'support', 'help', 'static', 'cdn', 'staging', 'test'];
export const MAX_BRAND_NAME = 60;
export const MAX_INVITE_TEMPLATE = 400;

export type BrandDraft = { displayName: string; lineHandle: string; inviteEn: string; inviteTh: string };
export type BrandProblem = 'name' | 'line' | 'invite';

export const toBrandDraft = (f: { display_name: string | null; line_handle: string | null; invite_template_en: string | null; invite_template_th: string | null }): BrandDraft => ({
  displayName: f.display_name ?? '', lineHandle: f.line_handle ?? '', inviteEn: f.invite_template_en ?? '', inviteTh: f.invite_template_th ?? '',
});

/** Same rules as set_franchise_brand in the database (migration 0024), so mistakes are caught before the request. */
export const parseBrandDraft = (d: BrandDraft): { ok: true; args: { p_display_name: string; p_line_handle: string; p_invite_en: string; p_invite_th: string } } | { ok: false; problem: BrandProblem } => {
  const name = d.displayName.trim();
  const line = d.lineHandle.trim().replace(/^@/, '');
  if (name.length > MAX_BRAND_NAME) return { ok: false, problem: 'name' };
  if (line !== '' && !LINE_HANDLE.test(line)) return { ok: false, problem: 'line' };
  if (d.inviteEn.trim().length > MAX_INVITE_TEMPLATE || d.inviteTh.trim().length > MAX_INVITE_TEMPLATE) return { ok: false, problem: 'invite' };
  return { ok: true, args: { p_display_name: name, p_line_handle: line, p_invite_en: d.inviteEn.trim(), p_invite_th: d.inviteTh.trim() } };
};

export type SubdomainProblem = 'format' | 'reserved';
/** Empty is fine (no web address). */
export const subdomainProblem = (raw: string): SubdomainProblem | null => {
  const s = raw.trim().toLowerCase();
  if (s === '') return null;
  if (!SUBDOMAIN.test(s)) return 'format';
  return RESERVED_SUBDOMAINS.includes(s) ? 'reserved' : null;
};

/** The reply of route_me. */
export const RouteResultSchema = z.object({ changed: z.boolean(), blocked: z.boolean(), outside: z.boolean(), franchise_id: z.string().nullable() });
export type RouteResult = z.infer<typeof RouteResultSchema>;

/** The position sent to route_me is rounded to two decimals (about a kilometre): enough to pick a territory, too coarse to follow a person. */
export const routingPosition = (p: { lat: number; lng: number }): { lat: number; lng: number } => ({ lat: Math.round(p.lat * 100) / 100, lng: Math.round(p.lng * 100) / 100 });
