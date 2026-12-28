'use client';
import { useEffect, useMemo, useState, type Dispatch, type SetStateAction } from 'react';
import { createTranslationsApi } from '@lelelolo/supabase';
import { spacing } from '@lelelolo/tokens';
import { languageProgress, translationLimit, type LanguageOption, type TranslatableEntity, type TranslatableField } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { useLoad } from '../lib/useLoad';
import { BASE_LANGUAGE, existingRows, extraWrites, mergeLoaded, textOf, withText, type FieldTexts, type Texts } from '../lib/translationTexts';
import { Button, Caption, Field, Muted, Notice, Row, Switch } from './ui';

const FIELDS: readonly TranslatableField[] = ['title', 'body'];

/** Writes the typed texts of every language except English (Thai included) as translations. Returns a sentence when something failed, else null. */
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
  if (english.title.trim() === '' && english.body.trim() === '') return { ok: false, text: 'Write the English text first.' };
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
  /** The fields this item has. Default: title and text. A Category has only its disclaimer. */
  fields?: readonly TranslatableField[];
  /** The words above each box. Default: Title and Text. */
  labels?: Readonly<Record<TranslatableField, string>>;
  /** The note above the chips. */
  hint?: string;
};

/**
 * One English box lives in the item's own form; this adds the other languages: a row of language chips, the boxes of the chosen language,
 * and Translate all. 50 languages are still one row of chips and two boxes (project rule: no long scrolling forms).
 */
export const TranslationEditor = ({ franchiseId, entity, itemId, english, texts, onTexts, disabled = false, translateAfterSend, fields = FIELDS, labels = { title: 'Title', body: 'Text (optional)' }, hint = 'Other languages. Choose a language, then write the title and text in it. Every language is optional.' }: Props) => {
  const client = getClient();
  const api = useMemo(() => (client ? createTranslationsApi(client) : null), [client]);
  const languages = useLoad<LanguageOption[]>(async () => {
    if (!api) return { data: null, error: { message: 'not connected' } };
    const r = await api.languages(franchiseId);
    return r.ok ? { data: r.data, error: null } : { data: null, error: { message: r.message } };
  }, true, franchiseId);
  const others = (languages.data ?? []).filter((l) => l.code !== BASE_LANGUAGE);
  const [chosen, setChosen] = useState<string>('');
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
      for (const f of fields) {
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
      <Muted>{hint}</Muted>
      {languages.error ? <Notice kind="error">{languages.error}</Notice> : null}
      <Row>
        {others.map((l) => <Button key={l.code} label={label(l)} variant={current?.code === l.code ? 'primary' : 'secondary'} onClick={() => setChosen(l.code)} disabled={disabled} />)}
      </Row>
      <Caption>{`${progress.done} of ${progress.total} languages written`}</Caption>
      {current ? (
        <>
          {fields.includes('title') ? <Field label={`${labels.title} (${current.nameEn})`} value={textOf(texts, current.code, 'title')} onChange={(v) => onTexts((cur) => withText(cur, current.code, 'title', v))} maxLength={translationLimit(entity, 'title')} /> : null}
          {fields.includes('body') ? <Field label={`${labels.body} (${current.nameEn})`} value={textOf(texts, current.code, 'body')} onChange={(v) => onTexts((cur) => withText(cur, current.code, 'body', v))} maxLength={translationLimit(entity, 'body')} /> : null}
          <Row><Button label={`Remove ${current.nameEn}`} variant="secondary" onClick={() => { void removeLanguage(current.code); }} disabled={disabled || working} /></Row>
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
