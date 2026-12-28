"""Patch 280: Translations step 3b. One shared TranslationEditor (language chips, a box per chosen language, Translate all) replaces the Thai boxes on Promos and Notices."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("280_translation_editor")
W = "apps/web/src"
p.create(W + "/lib/translationTexts.ts", r"""import { TRANSLATABLE_FIELDS, type TranslatableField, type TranslationRow } from '@lelelolo/types';

/** The texts of one item in one language, by field. English is not in here: it stays in the item's own boxes. */
export type FieldTexts = Readonly<Record<TranslatableField, string>>;
export type Texts = Readonly<Record<string, FieldTexts>>;

export const BASE_LANGUAGE = 'en';
/** Thai still lives in the item's old columns too (until step 5), so the item's save sends it with the item, not as a translation. */
export const LEGACY_LANGUAGE = 'th';
const BLANK: FieldTexts = { title: '', body: '' };

export const textOf = (texts: Texts, language: string, field: TranslatableField): string => texts[language]?.[field] ?? '';
export const withText = (texts: Texts, language: string, field: TranslatableField, value: string): Texts => ({ ...texts, [language]: { ...BLANK, ...texts[language], [field]: value } });

/** Fills only the empty places, so a text the person is typing is never replaced by what was loaded. */
export const mergeLoaded = (texts: Texts, rows: readonly TranslationRow[]): Texts =>
  rows.reduce<Texts>((acc, r) => (textOf(acc, r.language_code, r.field) === '' ? withText(acc, r.language_code, r.field, r.text_value) : acc), texts);

/** What exists, as rows (for "Translate all", which fills only what is empty). */
export const existingRows = (texts: Texts): TranslationRow[] =>
  Object.entries(texts).flatMap(([language_code, t]) => TRANSLATABLE_FIELDS.filter((f) => t[f].trim() !== '').map((field) => ({ field, language_code, text_value: t[field], source: 'typed' as const })));

/** The texts to write as translations after the item is saved: every language except English and the legacy one. */
export const extraWrites = (texts: Texts): { language: string; field: TranslatableField; text: string }[] =>
  Object.entries(texts).filter(([language]) => language !== BASE_LANGUAGE && language !== LEGACY_LANGUAGE)
    .flatMap(([language, t]) => TRANSLATABLE_FIELDS.filter((f) => t[f].trim() !== '').map((field) => ({ language, field, text: t[field].trim() })));

/** The first text that is longer than its limit, as a sentence for the person; null when all fit. */
export const tooLongProblem = (texts: Texts, limitOf: (field: TranslatableField) => number): string | null => {
  for (const [language, t] of Object.entries(texts)) {
    for (const f of TRANSLATABLE_FIELDS) {
      if (t[f].length > limitOf(f)) return `The ${f === 'title' ? 'title' : 'text'} in ${language} is longer than ${limitOf(f)} characters.`;
    }
  }
  return null;
};
""")
p.create(W + "/lib/translationTexts.test.ts", r"""import { describe, expect, it } from 'vitest';
import { existingRows, extraWrites, mergeLoaded, textOf, tooLongProblem, withText, type Texts } from './translationTexts';

describe('translation texts', () => {
  it('sets one field and keeps the other', () => {
    const t = withText(withText({}, 'vi', 'title', 'Xin chào'), 'vi', 'body', 'Nội dung');
    expect(textOf(t, 'vi', 'title')).toBe('Xin chào');
    expect(textOf(t, 'vi', 'body')).toBe('Nội dung');
    expect(textOf(t, 'ja', 'title')).toBe('');
  });
  it('loading never replaces what the person typed', () => {
    const typed: Texts = withText({}, 'vi', 'title', 'typed');
    const merged = mergeLoaded(typed, [{ field: 'title', language_code: 'vi', text_value: 'loaded', source: 'typed' }, { field: 'body', language_code: 'vi', text_value: 'loaded body', source: 'machine' }]);
    expect(textOf(merged, 'vi', 'title')).toBe('typed');
    expect(textOf(merged, 'vi', 'body')).toBe('loaded body');
  });
  it('extra writes skip English, Thai and empty texts and trim', () => {
    let t: Texts = withText({}, 'th', 'title', 'ไทย');
    t = withText(t, 'vi', 'title', '  Xin chào ');
    t = withText(t, 'vi', 'body', '   ');
    expect(extraWrites(t)).toEqual([{ language: 'vi', field: 'title', text: 'Xin chào' }]);
  });
  it('existing rows list only the filled places', () => {
    const rows = existingRows(withText(withText({}, 'vi', 'title', 'a'), 'th', 'body', ''));
    expect(rows.map((r) => `${r.language_code}.${r.field}`)).toEqual(['vi.title']);
  });
  it('names the first text over its limit', () => {
    const t = withText({}, 'vi', 'title', 'x'.repeat(61));
    expect(tooLongProblem(t, (f) => (f === 'title' ? 60 : 160))).toBe('The title in vi is longer than 60 characters.');
    expect(tooLongProblem(withText({}, 'vi', 'title', 'ok'), () => 60)).toBeNull();
  });
});
""")
p.create(W + "/components/TranslationEditor.tsx", r"""'use client';
import { useEffect, useMemo, useState, type Dispatch, type SetStateAction } from 'react';
import { createTranslationsApi } from '@lelelolo/supabase';
import { spacing } from '@lelelolo/tokens';
import { languageProgress, translationLimit, type LanguageOption, type TranslatableEntity, type TranslatableField } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { useLoad } from '../lib/useLoad';
import { BASE_LANGUAGE, LEGACY_LANGUAGE, existingRows, extraWrites, mergeLoaded, textOf, withText, type FieldTexts, type Texts } from '../lib/translationTexts';
import { Button, Caption, Field, Muted, Notice, Row, Switch } from './ui';

const FIELDS: readonly TranslatableField[] = ['title', 'body'];

/** Writes the typed texts of every language except English and Thai (those two travel with the item). Returns a sentence when something failed, else null. */
export const saveExtraTexts = async (entity: TranslatableEntity, id: string, texts: Texts): Promise<string | null> => {
  const client = getClient();
  if (!client) return 'not connected';
  const api = createTranslationsApi(client);
  const failedLanguages = new Set<string>();
  for (const w of extraWrites(texts)) {
    const r = await api.save(entity, id, w.field, w.language, w.text);
    if (!r.ok) failedLanguages.add(w.language);
  }
  return failedLanguages.size === 0 ? null : `These languages could not be saved: ${[...failedLanguages].join(', ')}.`;
};

/** "Translate all" for an item that exists: fills the empty places in every language, never replaces a text. Returns a sentence for the person. */
export const translateAllTexts = async (entity: TranslatableEntity, id: string, franchiseId: string | null, english: FieldTexts, texts: Texts): Promise<{ ok: boolean; text: string }> => {
  const client = getClient();
  if (!client) return { ok: false, text: 'not connected' };
  if (english.title.trim() === '') return { ok: false, text: 'Write the English title first.' };
  const api = createTranslationsApi(client);
  const languages = await api.languages(franchiseId);
  if (!languages.ok) return { ok: false, text: languages.message };
  const result = await api.translateMissing({ entity, id, source: english, languages: languages.data.map((l) => l.code), existing: existingRows(texts) });
  if (!result.ok) return { ok: false, text: result.message };
  const names = result.data.failedLanguages.map((c) => languages.data.find((l) => l.code === c)?.nameEn ?? c);
  const failed = names.length > 0 ? ` Could not translate: ${names.join(', ')}.` : '';
  return { ok: names.length === 0, text: `Translate all wrote ${result.data.written} text${result.data.written === 1 ? '' : 's'}.${failed}` };
};

type Props = {
  franchiseId: string | null;
  entity: TranslatableEntity;
  /** The saved item, or null while it is new (or not sent yet). */
  itemId: string | null;
  english: FieldTexts;
  texts: Texts;
  onTexts: Dispatch<SetStateAction<Texts>>;
  disabled?: boolean;
  /** For an item that cannot be changed after it is sent: the switch that runs Translate all right after sending. */
  translateAfterSend?: { value: boolean; onChange: (next: boolean) => void };
};

/**
 * One English box lives in the item's own form; this adds the other languages: a row of language chips, the boxes of the chosen language,
 * and Translate all. 50 languages are still one row of chips and two boxes (project rule: no long scrolling forms).
 */
export const TranslationEditor = ({ franchiseId, entity, itemId, english, texts, onTexts, disabled = false, translateAfterSend }: Props) => {
  const client = getClient();
  const api = useMemo(() => (client ? createTranslationsApi(client) : null), [client]);
  const languages = useLoad<LanguageOption[]>(async () => {
    if (!api) return { data: null, error: { message: 'not connected' } };
    const r = await api.languages(franchiseId);
    return r.ok ? { data: r.data, error: null } : { data: null, error: { message: r.message } };
  }, true, franchiseId);
  const others = (languages.data ?? []).filter((l) => l.code !== BASE_LANGUAGE);
  const [chosen, setChosen] = useState<string>(LEGACY_LANGUAGE);
  const [working, setWorking] = useState(false);
  const [note, setNote] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null);
  const current = others.find((l) => l.code === chosen) ?? others[0] ?? null;

  useEffect(() => {
    if (!api || !itemId) return;
    let live = true;
    void api.list(entity, itemId).then((r) => { if (live && r.ok) onTexts((cur) => mergeLoaded(cur, r.data)); });
    return () => { live = false; };
  }, [api, entity, itemId, onTexts]);

  const progress = languageProgress(languages.data ?? [], existingRows(texts), english);
  const reloadTexts = async (id: string) => {
    if (!api) return;
    const r = await api.list(entity, id);
    if (r.ok) onTexts((cur) => mergeLoaded(cur, r.data));
  };
  const translateAll = async () => {
    if (!itemId) return;
    setWorking(true); setNote(null);
    const r = await translateAllTexts(entity, itemId, franchiseId, english, texts);
    await reloadTexts(itemId);
    setNote({ kind: r.ok ? 'ok' : 'error', text: r.text });
    setWorking(false);
  };
  const removeLanguage = async (code: string) => {
    if (!api) return;
    setNote(null);
    if (itemId) {
      for (const f of FIELDS) {
        if (textOf(texts, code, f) === '') continue;
        const r = await api.remove(entity, itemId, f, code);
        if (!r.ok) { setNote({ kind: 'error', text: r.message }); return; }
      }
    }
    onTexts((cur) => Object.fromEntries(Object.entries(cur).filter(([key]) => key !== code)));
  };
  const label = (l: LanguageOption) => `${l.nativeName}${progress.missing.includes(l.code) ? '' : ' ✓'}`;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: spacing.sm }}>
      <Muted>Other languages. Choose a language, then write the title and text in it. Thai is required for now.</Muted>
      {languages.error ? <Notice kind="error">{languages.error}</Notice> : null}
      <Row>
        {others.map((l) => <Button key={l.code} label={label(l)} variant={current?.code === l.code ? 'primary' : 'secondary'} onClick={() => setChosen(l.code)} disabled={disabled} />)}
      </Row>
      <Caption>{`${progress.done} of ${progress.total} languages written`}</Caption>
      {current ? (
        <>
          <Field label={`Title (${current.nameEn})`} value={textOf(texts, current.code, 'title')} onChange={(v) => onTexts((cur) => withText(cur, current.code, 'title', v))} maxLength={translationLimit(entity, 'title')} />
          <Field label={`Text (${current.nameEn}, optional)`} value={textOf(texts, current.code, 'body')} onChange={(v) => onTexts((cur) => withText(cur, current.code, 'body', v))} maxLength={translationLimit(entity, 'body')} />
          {current.code === LEGACY_LANGUAGE ? null : <Row><Button label={`Remove ${current.nameEn}`} variant="secondary" onClick={() => { void removeLanguage(current.code); }} disabled={disabled || working} /></Row>}
        </>
      ) : null}
      {translateAfterSend ? (
        <Switch label="Translate into the other languages after sending (fills only empty places)" value={translateAfterSend.value} onChange={translateAfterSend.onChange} disabled={disabled} />
      ) : (
        <Row>
          <Button label={working ? 'Translating…' : 'Translate all'} variant="secondary" onClick={() => { void translateAll(); }} disabled={disabled || working || !itemId} />
          {itemId ? <Muted>Fills only the empty places from the English text. A text you typed is never replaced.</Muted> : <Muted>Save first, then Translate all is ready.</Muted>}
        </Row>
      )}
      {note ? <Notice kind={note.kind}>{note.text}</Notice> : null}
    </div>
  );
};
""")

p.replace_once("apps/web/package.json", '    "@lelelolo/tokens": "*",\n', '    "@lelelolo/supabase": "*",\n    "@lelelolo/tokens": "*",\n')
p.replace_once("apps/web/next.config.mjs", "['@lelelolo/tokens', '@lelelolo/types']", "['@lelelolo/tokens', '@lelelolo/types', '@lelelolo/supabase', '@lelelolo/i18n', '@lelelolo/vendor-core']")

# ---- PromoEditor
P = W + "/components/PromoEditor.tsx"
p.replace_once(P, "import { dayRangeProblem, promoActions, type PromoAction, type PromoRow } from '@lelelolo/types';", "import { dayRangeProblem, promoActions, translationLimit, type PromoAction, type PromoRow } from '@lelelolo/types';")
p.replace_once(P, "import { Button, Card, Field, Muted, Notice, Row, Select, Switch, Table } from './ui';", "import { Button, Card, Field, Muted, Notice, Row, Select, Switch, Table } from './ui';\nimport { TranslationEditor, saveExtraTexts } from './TranslationEditor';\nimport { textOf, tooLongProblem, type Texts } from '../lib/translationTexts';")
p.replace_once(P, "titleEn: string; titleTh: string; bodyEn: string; bodyTh: string;", "titleEn: string; bodyEn: string;")
p.replace_once(P, "titleEn: '', titleTh: '', bodyEn: '', bodyTh: '',", "titleEn: '', bodyEn: '',")
p.replace_once(P, "  const [problem, setProblem] = useState<string | null>(null);\n", "  const [problem, setProblem] = useState<string | null>(null);\n  const [texts, setTexts] = useState<Texts>({});\n")
p.replace_once(P, "if (draft.titleEn.trim() === '' || draft.titleTh.trim() === '') { setProblem('Write the title in English and in Thai.'); return; }", "if (draft.titleEn.trim() === '' || textOf(texts, 'th', 'title').trim() === '') { setProblem('Write the title in English and in Thai.'); return; }")
p.replace_once(P, "if (draft.titleEn.length > 60 || draft.titleTh.length > 60 || draft.bodyEn.length > 160 || draft.bodyTh.length > 160) { setProblem('Titles can be 60 characters and text 160.'); return; }", "const tooLong = tooLongProblem(texts, (f) => translationLimit('promo', f)) ?? (draft.titleEn.length > translationLimit('promo', 'title') || draft.bodyEn.length > translationLimit('promo', 'body') ? 'Titles can be 60 characters and text 160.' : null);\n    if (tooLong) { setProblem(tooLong); return; }")
p.replace_once(P, "p_title_th: draft.titleTh.trim(), p_body_en: draft.bodyEn.trim(), p_body_th: draft.bodyTh.trim(),", "p_title_th: textOf(texts, 'th', 'title').trim(), p_body_en: draft.bodyEn.trim(), p_body_th: textOf(texts, 'th', 'body').trim(),")
p.replace_once(P, "    if (ok) setDraft(null);\n", "    if (!ok) return;\n    const extra = id ? await saveExtraTexts('promo', id, texts) : null;\n    if (extra) { setProblem(extra); return; }\n    setDraft(null);\n")
p.replace_once(P, "  const edit = (p: PromoRow) => setDraft({", "  const edit = (p: PromoRow) => { setTexts({ th: { title: p.title_th, body: p.body_th } }); openDraft(p); };\n  const openDraft = (p: PromoRow) => setDraft({")
p.replace_once(P, "id: p.id, titleEn: p.title_en, titleTh: p.title_th, bodyEn: p.body_en, bodyTh: p.body_th,", "id: p.id, titleEn: p.title_en, bodyEn: p.body_en,")
p.replace_once(P, "onClick={() => { setProblem(null); setDraft(empty); }}", "onClick={() => { setProblem(null); setTexts({}); setDraft(empty); }}")
p.replace_once(P, "          <Field label=\"Title (Thai)\" value={draft.titleTh} onChange={(v) => set({ titleTh: v })} maxLength={60} />\n", "")
p.replace_once(P, "          <Field label=\"Text (Thai, optional)\" value={draft.bodyTh} onChange={(v) => set({ bodyTh: v })} maxLength={160} />\n", "          <TranslationEditor franchiseId={franchiseId} entity=\"promo\" itemId={draft.id} english={{ title: draft.titleEn, body: draft.bodyEn }} texts={texts} onTexts={setTexts} disabled={busy} />\n")

# ---- NoticeSender
N = W + "/components/NoticeSender.tsx"
p.replace_once(N, "import { Button, Card, Field, Muted, Notice, Row, Table } from './ui';", "import { translationLimit } from '@lelelolo/types';\nimport { Button, Card, Field, Muted, Notice, Row, Table } from './ui';\nimport { TranslationEditor, saveExtraTexts, translateAllTexts } from './TranslationEditor';\nimport { textOf, tooLongProblem, type Texts } from '../lib/translationTexts';")
p.replace_once(N, "  const [titleTh, setTitleTh] = useState('');\n  const [bodyEn, setBodyEn] = useState('');\n  const [bodyTh, setBodyTh] = useState('');\n", "  const [bodyEn, setBodyEn] = useState('');\n  const [texts, setTexts] = useState<Texts>({});\n  const [translateAfter, setTranslateAfter] = useState(true);\n  const [afterNote, setAfterNote] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null);\n")
p.replace_once(N, "if (titleEn.trim() === '' || titleTh.trim() === '') { setProblem('Write the title in English and in Thai.'); return; }", "if (titleEn.trim() === '' || textOf(texts, 'th', 'title').trim() === '') { setProblem('Write the title in English and in Thai.'); return; }")
p.replace_once(N, "if (titleEn.length > 60 || titleTh.length > 60 || bodyEn.length > 300 || bodyTh.length > 300) { setProblem('Titles can be 60 characters and text 300.'); return; }", "const tooLong = tooLongProblem(texts, (f) => translationLimit('notice', f)) ?? (titleEn.length > translationLimit('notice', 'title') || bodyEn.length > translationLimit('notice', 'body') ? 'Titles can be 60 characters and text 300.' : null);\n    if (tooLong) { setProblem(tooLong); return; }")
p.replace_once(N, "    const ok = await run(() => client.rpc('send_notice', { p_franchise: franchiseId, p_title_en: titleEn.trim(), p_title_th: titleTh.trim(), p_body_en: bodyEn.trim(), p_body_th: bodyTh.trim() }), 'Notice sent.', sent.reload);\n    if (ok) { setTitleEn(''); setTitleTh(''); setBodyEn(''); setBodyTh(''); }\n",
"""    setAfterNote(null);
    const english = { title: titleEn.trim(), body: bodyEn.trim() };
    const snapshot = texts;
    const ok = await run(() => client.rpc('send_notice', { p_franchise: franchiseId, p_title_en: english.title, p_title_th: textOf(snapshot, 'th', 'title').trim(), p_body_en: english.body, p_body_th: textOf(snapshot, 'th', 'body').trim() }), 'Notice sent.', sent.reload);
    if (!ok) return;
    setTitleEn(''); setBodyEn(''); setTexts({});
    // send_notice returns the number of customers, not the notice, so the new notice is found by its title.
    const latest = client.from('notices').select('id').eq('title_en', english.title).order('created_at', { ascending: false }).limit(1);
    const found = await (franchiseId === null ? latest.is('franchise_id', null) : latest.eq('franchise_id', franchiseId));
    const id = found.data?.[0]?.id;
    if (typeof id !== 'string') { setAfterNote({ kind: 'error', text: 'The notice was sent, but its other languages could not be saved.' }); return; }
    const saveProblem = await saveExtraTexts('notice', id, snapshot);
    const translated = translateAfter ? await translateAllTexts('notice', id, franchiseId, english, snapshot) : null;
    const lines = [saveProblem, translated?.text].filter((t): t is string => typeof t === 'string');
    if (lines.length > 0) setAfterNote({ kind: saveProblem || (translated && !translated.ok) ? 'error' : 'ok', text: lines.join(' ') });
""")
p.replace_once(N, "Write it in both languages. At most", "Write it in English and Thai, and in any other language you choose. At most")
p.replace_once(N, "        <Field label=\"Title (Thai)\" value={titleTh} onChange={setTitleTh} maxLength={60} />\n", "")
p.replace_once(N, "        <Field label=\"Text (Thai, optional)\" value={bodyTh} onChange={setBodyTh} maxLength={300} />\n", "        <TranslationEditor franchiseId={franchiseId} entity=\"notice\" itemId={null} english={{ title: titleEn, body: bodyEn }} texts={texts} onTexts={setTexts} disabled={busy} translateAfterSend={{ value: translateAfter, onChange: setTranslateAfter }} />\n")
p.replace_once(N, "        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}\n", "        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}\n        {afterNote ? <Notice kind={afterNote.kind}>{afterNote.text}</Notice> : null}\n")

# ---- docs
p.replace_once("docs/MASTER_PLAN.md", "| **AI Translate** |", "| **Languages**, **Translations**, **Translate all** | Website editors for Promos and Notices: the row of language chips (Languages), the title and text written in each language (Translations), and the button that fills the empty places by machine (Translate all) | Approved 2026-12-18 (the user answered go) |\n| **AI Translate** |")
p.replace_once("docs/STATUS.md", "- Translations, step 3a of 5, the plumbing for the editor", "- Translations, step 3b of 5, the editor (2026-12-18, patch 280): one shared TranslationEditor on the website Promos and Notices replaces the Thai boxes: language chips with an x-of-y count, the title and text of the chosen language, Remove, and Translate all (fills only empty places; on a new Promo after it is saved, on a Notice by a switch that runs after sending). Thai is still required and still travels with the item. NOT built yet (step 3c): a Master Languages screen and per-Country languages, so a new language still needs SQL. Right-to-left is not planned. Not seen in a browser yet.\n- Translations, step 3a of 5, the plumbing for the editor")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-18  Translations (step 3b of 5): Promos and Notices on the website now have language chips, one title and text box per chosen language, and Translate all, instead of fixed Thai boxes.\n")
p.apply()
