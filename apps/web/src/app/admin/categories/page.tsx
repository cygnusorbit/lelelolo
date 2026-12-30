'use client';
import { useEffect, useState } from 'react';
import { createTranslationsApi } from '@lelelolo/supabase';
import { sizes, spacing } from '@lelelolo/tokens';
import { guessCategoryIconName, MAX_DISCLAIMER, MAX_DOCUMENTS_PER_CATEGORY, PRIVACY_LEVELS, parseDocumentList, type PrivacyLevel } from '@lelelolo/types';
import { Shell } from '../../../components/Shell';
import { Area, Button, Card, Muted, Notice, Row, Select, Switch, Table, inputStyle } from '../../../components/ui';
import { buildTree, moveCategory, treeToPayload } from '../../../lib/categoryTree';
import { IconPicker } from '../../../components/IconPicker';
import { TranslationEditor, saveExtraTexts } from '../../../components/TranslationEditor';
import { onlyFields, tooLongProblem, type Texts } from '../../../lib/translationTexts';
import { CategoryManagerModal } from '../../../components/CategoryManager';
import { IonFontFace, IonIcon } from '../../../components/IonIcon';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Category = { id: string; group_name: string; name: string; instant_request: boolean; is_restaurant: boolean; active: boolean; required_documents: string[]; disclaimer_en: string | null; icon: string | null; icon_path: string | null; group_id: string; sort_order: number; privacy_level: PrivacyLevel };

export default function Categories() {
  const client = getClient();
  const { data, error, loading, reload } = useLoad<Category[]>(async () => (client ? client.from('categories').select('id, group_name, name, icon, icon_path, group_id, sort_order, instant_request, is_restaurant, active, required_documents, disclaimer_en, privacy_level').order('sort_order') : { data: null, error: { message: 'not connected' } }));
  const [moveMessage, setMoveMessage] = useState<string | null>(null);
  const { busy, message, run } = useAction();
  const [pick, setPick] = useState('');
  const [manage, setManage] = useState(false);
  const groups = useLoad<{ id: string; name: string; sort_order: number }[]>(async () => (client ? client.from('category_groups').select('id, name, sort_order').order('sort_order') : { data: null, error: { message: 'not connected' } }));
  const refresh = () => { void reload(); void groups.reload(); };
  const [iconPick, setIconPick] = useState('');
  const [docs, setDocs] = useState('');
  const [en, setEn] = useState('');
  const [texts, setTexts] = useState<Texts>({});
  const [namePick, setNamePick] = useState('');
  const [nameTexts, setNameTexts] = useState<Texts>({});
  const [nameNote, setNameNote] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null);
  const [working, setWorking] = useState(false);
  const [privacy, setPrivacy] = useState<PrivacyLevel>('standard');
  const [problem, setProblem] = useState<string | null>(null);
  const chosen = (data ?? []).find((c) => c.id === pick) ?? null;
  const iconCategory = (data ?? []).find((c) => c.id === iconPick) ?? null;
  const setIcon = (icon: string | null) => (iconCategory ? run(async () => (client ? client.from('categories').update({ icon }).eq('id', iconCategory.id) : { error: { message: 'not connected' } }), 'Icon saved', reload) : Promise.resolve(false));
  const pictureTypes: Readonly<Record<string, string>> = { 'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp' };
  const uploadPicture = (file: File | undefined) => {
    if (!client || !iconCategory || !file) return;
    const ext = pictureTypes[file.type];
    if (!ext) { setProblem('Use a PNG, JPG or WebP picture.'); return; }
    if (file.size > 500_000) { setProblem('The picture is too large. Keep it under 500 KB.'); return; }
    setProblem(null);
    const path = `${iconCategory.id}/icon-${Date.now()}.${ext}`;
    void run(async () => {
      const up = await client.storage.from('category-icons').upload(path, file, { contentType: file.type });
      if (up.error) return { error: up.error };
      return client.rpc('set_category_icon_image', { p_category: iconCategory.id, p_path: path });
    }, 'Picture saved', reload);
  };
  const removePicture = () => { if (client && iconCategory) void run(async () => client.rpc('set_category_icon_image', { p_category: iconCategory.id, p_path: null }), 'Picture removed', reload); };
  useEffect(() => {
    setDocs((chosen?.required_documents ?? []).join('\n')); setEn(chosen?.disclaimer_en ?? ''); setTexts({}); setPrivacy(chosen?.privacy_level ?? 'standard'); setProblem(null);
  }, [chosen?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  const nameCategory = (data ?? []).find((c) => c.id === namePick) ?? null;
  useEffect(() => { setNameTexts({}); setNameNote(null); }, [namePick]);
  const saveNames = async () => {
    if (!nameCategory) return;
    const names = onlyFields(nameTexts, ['title']);
    const tooLong = tooLongProblem(names, () => 60);
    if (tooLong) { setNameNote({ kind: 'error', text: tooLong.replace('text', 'name') }); return; }
    setWorking(true); setNameNote(null);
    const failed = await saveExtraTexts('category', nameCategory.id, names);
    setWorking(false);
    setNameNote(failed ? { kind: 'error', text: failed } : { kind: 'ok', text: 'Names saved.' });
  };
  /** Fills every empty place of every category in every language, one category at a time. A name that exists is never replaced. */
  const translateAllNames = async () => {
    if (!client) return;
    setWorking(true); setNameNote(null);
    const api = createTranslationsApi(client);
    const languages = await api.languages(null);
    if (!languages.ok) { setWorking(false); setNameNote({ kind: 'error', text: languages.message }); return; }
    const codes = languages.data.map((l) => l.code);
    let written = 0; const failedLanguages = new Set<string>();
    for (const c of data ?? []) {
      const existing = await api.list('category', c.id);
      if (!existing.ok) { failedLanguages.add('(could not read)'); continue; }
      const r = await api.translateMissing({ entity: 'category', id: c.id, source: { title: c.name, body: '' }, languages: codes, existing: existing.data.filter((x) => x.field === 'title') });
      if (r.ok) { written += r.data.written; r.data.failedLanguages.forEach((l) => failedLanguages.add(l)); } else failedLanguages.add('(service)');
    }
    setWorking(false);
    setNameNote({ kind: failedLanguages.size === 0 ? 'ok' : 'error', text: `Translate all wrote ${written} name${written === 1 ? '' : 's'}.${failedLanguages.size > 0 ? ` Could not do: ${[...failedLanguages].join(', ')}. Press it again to retry.` : ''}` });
  };
  const saveRules = async () => {
    if (!client || !chosen) return;
    const list = parseDocumentList(docs);
    if (!list.ok) { setProblem(list.problem === 'count' ? `A category can ask for ${MAX_DOCUMENTS_PER_CATEGORY} documents at most.` : 'Each document name needs 2 to 60 characters.'); return; }
    const disclaimers = onlyFields(texts, ['body']);
    const tooLong = tooLongProblem(disclaimers, () => MAX_DISCLAIMER);
    if (tooLong) { setProblem(tooLong); return; }
    setProblem(null);
    const saved = await run(async () => client.rpc('set_category_requirements', { p_category: chosen.id, p_documents: list.names, p_disclaimer_en: en.trim() || null, p_privacy: privacy }), 'Verification rules saved', reload);
    if (!saved) return;
    const extra = await saveExtraTexts('category', chosen.id, disclaimers);
    if (extra) setProblem(extra);
  };

  // Moving a category to another group goes through the same function as the pop-up, so the saved order stays valid.
  const moveTo = async (c: Category, groupId: string) => {
    if (!client || groupId === c.group_id) return;
    setMoveMessage(null);
    const tree = moveCategory(buildTree(groups.data ?? [], data ?? []), c.id, groupId, null);
    const r = await client.rpc('save_category_order', { p_tree: treeToPayload(tree) });
    if (r.error) setMoveMessage(r.error.message); else refresh();
  };
  const patch = (id: string, change: Partial<Pick<Category, 'instant_request' | 'is_restaurant' | 'active'>>) =>
    run(async () => (client ? client.from('categories').update(change).eq('id', id) : { error: { message: 'not connected' } }), 'Saved', reload);

  return (
    <Shell area="master" title="Categories">
      <IonFontFace />
      {manage ? <CategoryManagerModal groups={groups.data ?? []} cats={data ?? []} onChanged={refresh} onClose={() => setManage(false)} /> : null}
      <Card title="Service categories" action={<Button label="Add group & category" onClick={() => setManage(true)} />}>
        <Muted>"Request now" lets customers ask for this service and get offers within minutes. Turn it on only for urgent services such as plumbing or electrical. "Restaurant" decides the name of the order app for shops in this category: Kitchen when it is on, BackStore when it is off. Hiding a category hides it from new shops and search.</Muted>
        {error ? <Notice kind="error">{error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        {moveMessage ? <Notice kind="error">{moveMessage}</Notice> : null}
        <Table
          head={['Group', 'Category', 'Icon', 'Request now', 'Restaurant', 'Visible']}
          empty="No categories yet."
          loading={loading}
          rows={(data ?? []).map((c) => [
            <select key={`g${c.id}`} aria-label={`Group of ${c.name}`} value={c.group_id} disabled={busy} style={{ ...inputStyle, minWidth: 160 }} onChange={(e) => { void moveTo(c, e.target.value); }}>
              {(groups.data ?? []).map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
            </select>,
            c.name,
            <span key={`c${c.id}`} style={{ display: 'inline-flex', alignItems: 'center', gap: spacing.sm }}><IonIcon name={c.icon ?? guessCategoryIconName(c.name)} size={24} />{c.icon ?? 'Automatic'}</span>,
            <Switch key={`i${c.id}`} label={c.instant_request ? 'On' : 'Off'} value={c.instant_request} disabled={busy} onChange={(v) => { void patch(c.id, { instant_request: v }); }} />,
            <Switch key={`r${c.id}`} label={c.is_restaurant ? 'On' : 'Off'} value={c.is_restaurant} disabled={busy} onChange={(v) => { void patch(c.id, { is_restaurant: v }); }} />,
            <Switch key={`a${c.id}`} label={c.active ? 'Shown' : 'Hidden'} value={c.active} disabled={busy} onChange={(v) => { void patch(c.id, { active: v }); }} />,
          ])}
        />
      </Card>

      <Card title="Category icon">
        <Muted>The icon shown for this category in the customer app. Pick from the Expo icon set (Ionicons). With "automatic" the app guesses an icon from the category name. A new icon shows in the app the next time it loads the list.</Muted>
        <Select label="Category" value={iconPick} onChange={setIconPick} options={[{ value: '', label: 'Choose a category' }, ...(data ?? []).map((c) => ({ value: c.id, label: `${c.group_name} · ${c.name}` }))]} />
        {iconCategory ? (
          <>
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: spacing.md }}><IonIcon name={iconCategory.icon ?? guessCategoryIconName(iconCategory.name)} size={40} /><Muted>{iconCategory.icon ? `Current icon: ${iconCategory.icon}` : `Automatic: the app shows ${guessCategoryIconName(iconCategory.name)}`}</Muted></span>
            <IconPicker value={iconCategory.icon} onPick={(n) => { void setIcon(n); }} disabled={busy} />
            <Muted>Or upload your own picture (PNG, JPG or WebP, under 500 KB, best as a square with a transparent background). It is shown instead of the icon above, at the same size, in the customer app.</Muted>
            {iconCategory.icon_path && client ? <img alt={`Picture for ${iconCategory.name}`} src={client.storage.from('category-icons').getPublicUrl(iconCategory.icon_path).data.publicUrl} width={sizes.serviceIcon} height={sizes.serviceIcon} style={{ objectFit: 'contain' }} /> : null}
            <Row>
              <input type="file" accept="image/png,image/jpeg,image/webp" aria-label={`Upload a picture for ${iconCategory.name}`} disabled={busy} onChange={(e) => { uploadPicture(e.target.files?.[0]); e.target.value = ''; }} />
              {iconCategory.icon_path ? <Button label="Remove picture" variant="secondary" onClick={removePicture} disabled={busy} /> : null}
            </Row>
          </>
        ) : null}
      </Card>

      <Card title="Category names">
        <Muted>The name of a category in each language. English is the name in the table above (change it with Add group &amp; category). A language with no name shows the English name. Names show in the apps the next time they load the list.</Muted>
        {nameNote ? <Notice kind={nameNote.kind}>{nameNote.text}</Notice> : null}
        <Row>
          <Button label={working ? 'Translating…' : 'Translate all categories'} variant="secondary" onClick={() => { void translateAllNames(); }} disabled={working || busy || (data ?? []).length === 0} />
          <Muted>Fills only the empty places in every language. A name you typed is never replaced.</Muted>
        </Row>
        <Select label="Category" value={namePick} onChange={setNamePick} options={[{ value: '', label: 'Choose a category' }, ...(data ?? []).map((c) => ({ value: c.id, label: `${c.group_name} · ${c.name}` }))]} />
        {nameCategory ? (
          <>
            <TranslationEditor franchiseId={null} entity="category" itemId={nameCategory.id} english={{ title: nameCategory.name, body: '' }} texts={nameTexts} onTexts={setNameTexts} disabled={busy || working}
              fields={['title']} labels={{ title: 'Name', body: 'Text' }} hint="Choose a language, then write the category name in it. Every language is optional." />
            <Row><Button label={working ? 'Saving…' : 'Save names'} onClick={() => { void saveNames(); }} disabled={working || busy} /></Row>
          </>
        ) : null}
      </Card>

      <Card title="Verification rules">
        <Muted>Choose the documents a vendor in this category must send (for example a licence). Franchise staff check each one. When every document is approved the shop shows a Verified badge. Leave the list empty if no proof is needed. The disclaimer is shown to customers on the shop page. A private category hides the shop description and address from the public web page.</Muted>
        <Select label="Category" value={pick} onChange={setPick} options={[{ value: '', label: 'Choose a category' }, ...(data ?? []).map((c) => ({ value: c.id, label: `${c.group_name} · ${c.name}` }))]} />
        {chosen ? (
          <>
            <Area label="Required documents (one per line)" value={docs} onChange={setDocs} placeholder={'Professional licence\nInsurance certificate'} />
            <Area label="Disclaimer in English" value={en} onChange={setEn} maxLength={MAX_DISCLAIMER} rows={3} />
            <TranslationEditor franchiseId={null} entity="category" itemId={chosen.id} english={{ title: '', body: en }} texts={texts} onTexts={setTexts} disabled={busy}
              fields={['body']} labels={{ title: 'Title', body: 'Disclaimer' }} hint="Other languages. Choose a language, then write the disclaimer in it. Every language is optional; a customer sees English where a language has none." />
            <Select label="Privacy" value={privacy} onChange={(v) => setPrivacy(PRIVACY_LEVELS.find((l) => l === v) ?? 'standard')} options={[{ value: 'standard', label: 'Standard' }, { value: 'private', label: 'Private (hide description and address on the web)' }]} />
            {problem ? <Notice kind="error">{problem}</Notice> : null}
            <Row><Button label="Save verification rules" onClick={() => { void saveRules(); }} disabled={busy} /></Row>
          </>
        ) : null}
      </Card>
    </Shell>
  );
}
