import { describe, expect, it } from 'vitest';
import { checkDocumentFile, parseDocumentList, pickDisclaimer, requirementLines, toDocumentView, toShopPublicInfo, verificationProgress } from './verification';
import { friendlyOrderError } from './orderView';

describe('verification helpers', () => {
  it('matches each required document with what was sent', () => {
    const docs = [toDocumentView({ id: 'd1', vendor_id: 'v', franchise_id: 'f', label: 'Licence', path: 'v/a.jpg', status: 'rejected', reason: 'Blurry', created_at: '' })];
    const lines = requirementLines(['Licence', 'Insurance'], docs);
    expect(lines).toEqual([{ label: 'Licence', status: 'rejected', reason: 'Blurry', documentId: 'd1' }, { label: 'Insurance', status: 'missing', reason: null, documentId: null }]);
    expect(verificationProgress(lines)).toEqual({ approved: 0, total: 2 });
    expect(verificationProgress(requirementLines([], []))).toEqual({ approved: 0, total: 0 });
  });
  it('reads the documents box like the database does', () => {
    expect(parseDocumentList(' Licence \n\nLicence\nInsurance\n')).toEqual({ ok: true, names: ['Licence', 'Insurance'] });
    expect(parseDocumentList('x')).toEqual({ ok: false, problem: 'name' });
    expect(parseDocumentList(Array.from({ length: 9 }, (_, i) => `Doc ${i}`).join('\n'))).toEqual({ ok: false, problem: 'count' });
    expect(parseDocumentList('')).toEqual({ ok: true, names: [] });
  });
  it('accepts photos and PDFs up to 5 MB', () => {
    expect(checkDocumentFile('application/pdf', 1000)).toEqual({ ok: true, ext: 'pdf' });
    expect(checkDocumentFile('image/png', 5 * 1024 * 1024)).toEqual({ ok: true, ext: 'png' });
    expect(checkDocumentFile('image/gif', 10)).toEqual({ ok: false, problem: 'type' });
    expect(checkDocumentFile('image/png', 5 * 1024 * 1024 + 1)).toEqual({ ok: false, problem: 'size' });
    expect(checkDocumentFile('image/png', 0)).toEqual({ ok: false, problem: 'empty' });
  });
  it('shows the disclaimer in the reader\'s language (Thai included), else English, else none', () => {
    expect(pickDisclaimer('En', 'ไทย')).toBe('ไทย');
    expect(pickDisclaimer('En', 'Tiếng Việt')).toBe('Tiếng Việt');
    expect(pickDisclaimer('En', '  ')).toBe('En');
    expect(pickDisclaimer('En')).toBe('En');
    expect(pickDisclaimer(null, ' ')).toBeNull();
    expect(pickDisclaimer(' ')).toBeNull();
  });
  it('reads the public info of a shop', () => {
    expect(toShopPublicInfo({ verified: true, logo_path: 'v/l.png', banner_path: null, categories: { disclaimer_en: 'x' } })).toEqual({ verified: true, founding: false, logoPath: 'v/l.png', bannerPath: null, disclaimerEn: 'x', categoryId: null, disclaimerOther: null });
    expect(toShopPublicInfo({ verified: false, logo_path: null, banner_path: null, categories: null }).disclaimerEn).toBeNull();
  });
  it('turns the new database messages into plain words', () => {
    const msgs = ['document names must be 2 to 60 characters', 'a category can require 8 documents at most', 'disclaimer is too long', 'privacy level is not allowed', 'category not found', 'only providers can send documents', 'this document is not required for your category', 'document not found', 'document was already reviewed', 'say why the document was rejected', 'only vendors can set a shop image', 'image kind is not allowed'];
    const shown = msgs.map((m) => friendlyOrderError(m));
    for (const s of shown) expect(s).not.toBe(friendlyOrderError('something else entirely'));
    expect(friendlyOrderError('say why the document was rejected')).toMatch(/why/i);
  });
});
