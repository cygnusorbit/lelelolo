import { z } from 'zod';

/** Category requirements, vendor documents and the verified badge (Phase 21B, migration 0027). */
export const MAX_DOCUMENT_BYTES = 5 * 1024 * 1024;
export const MAX_DOCUMENTS_PER_CATEGORY = 8;
export const MAX_DOCUMENT_NAME = 60;
export const MAX_DISCLAIMER = 500;
export const PRIVACY_LEVELS = ['standard', 'private'] as const;
export type PrivacyLevel = (typeof PRIVACY_LEVELS)[number];

/** Photo or PDF types the vendor may send. The extension of the stored file follows the type. */
export const DOCUMENT_TYPES: Readonly<Record<string, string>> = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'application/pdf': 'pdf' };

export type ReviewStatus = 'pending' | 'approved' | 'rejected';
export const DocumentRowSchema = z.object({
  id: z.string(), vendor_id: z.string(), franchise_id: z.string(), label: z.string(), path: z.string(),
  status: z.enum(['pending', 'approved', 'rejected']), reason: z.string().nullable(), created_at: z.string(),
});
export type DocumentRow = z.infer<typeof DocumentRowSchema>;
export type DocumentView = { id: string; label: string; path: string; status: ReviewStatus; reason: string | null };
export const toDocumentView = (r: DocumentRow): DocumentView => ({ id: r.id, label: r.label, path: r.path, status: r.status, reason: r.reason });

export type RequirementLine = { label: string; status: ReviewStatus | 'missing'; reason: string | null; documentId: string | null };
/** One line per required document: what the vendor has sent for it and where it stands. */
export const requirementLines = (required: readonly string[], docs: readonly DocumentView[]): RequirementLine[] =>
  required.map((label) => {
    const d = docs.find((x) => x.label === label);
    return d ? { label, status: d.status, reason: d.reason, documentId: d.id } : { label, status: 'missing', reason: null, documentId: null };
  });

export const verificationProgress = (lines: readonly RequirementLine[]): { approved: number; total: number } => ({ approved: lines.filter((l) => l.status === 'approved').length, total: lines.length });

/** The category form's documents box: one name per line, blanks and repeats dropped (the database does the same). */
export const parseDocumentList = (text: string): { ok: true; names: string[] } | { ok: false; problem: 'name' | 'count' } => {
  const names: string[] = [];
  for (const raw of text.split('\n')) {
    const n = raw.trim();
    if (n === '') continue;
    if (n.length < 2 || n.length > MAX_DOCUMENT_NAME) return { ok: false, problem: 'name' };
    if (!names.includes(n)) names.push(n);
  }
  return names.length > MAX_DOCUMENTS_PER_CATEGORY ? { ok: false, problem: 'count' } : { ok: true, names };
};

/** A file the vendor picked: allowed type and size, and the name it will be stored under. */
export const checkDocumentFile = (type: string, bytes: number): { ok: true; ext: string } | { ok: false; problem: 'type' | 'size' | 'empty' } => {
  const ext = DOCUMENT_TYPES[type];
  if (!ext) return { ok: false, problem: 'type' };
  if (bytes <= 0) return { ok: false, problem: 'empty' };
  return bytes > MAX_DOCUMENT_BYTES ? { ok: false, problem: 'size' } : { ok: true, ext };
};

/** The disclaimer in the reader's language (`other`, Thai included), else English; null when the category has none. */
export const pickDisclaimer = (en: string | null, other: string | null = null): string | null => {
  if (other && other.trim() !== '') return other;
  return en && en.trim() !== '' ? en : null;
};

export const PublicInfoRowSchema = z.object({
  verified: z.boolean(), founding_at: z.string().nullable().optional(), logo_path: z.string().nullable(), banner_path: z.string().nullable(),
  categories: z.object({ id: z.string().optional(), disclaimer_en: z.string().nullable() }).nullable(),
});
export type ShopPublicInfo = { verified: boolean; founding: boolean; logoPath: string | null; bannerPath: string | null; disclaimerEn: string | null;
  /** The category's id, to look up its disclaimer in another language. */ categoryId: string | null; /** The disclaimer in a language other than English, Thai included (filled by the shop front api), else null. */ disclaimerOther: string | null };
export const toShopPublicInfo = (r: z.infer<typeof PublicInfoRowSchema>): ShopPublicInfo => ({
  verified: r.verified, founding: r.founding_at != null, logoPath: r.logo_path, bannerPath: r.banner_path, disclaimerEn: r.categories?.disclaimer_en ?? null, categoryId: r.categories?.id ?? null, disclaimerOther: null,
});
