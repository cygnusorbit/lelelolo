'use client';
import { useEffect, useState } from 'react';
import { parseBrandDraft, parseTerritory, toBrandDraft, type BrandDraft, type BrandProblem } from '@lelelolo/types';
import { spacing, textStyles } from '@lelelolo/tokens';
import { Shell } from '../../../components/Shell';
import { TranslationEditor, saveExtraTexts } from '../../../components/TranslationEditor';
import { TerritoryMap } from '../../../components/TerritoryMap';
import { Button, Card, Field, H2, Muted, Notice, Row } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useStyleScope } from '../../../lib/useStyleScope';
import { useAction, useLoad } from '../../../lib/useLoad';
import { themeVar } from '../../../lib/webTheme';
import { tooLongProblem, type Texts } from '../../../lib/translationTexts';

type BrandRow = { name: string; display_name: string | null; logo_path: string | null; line_handle: string | null; invite_template_en: string | null; territory: unknown };

const PROBLEMS: Record<BrandProblem, string> = {
  name: 'The display name can be up to 60 characters.',
  line: 'The LINE account looks wrong. Use the Official Account ID, 3 to 40 letters, numbers, dots, dashes or underscores, for example @myshop.',
  invite: 'Each invite message can be up to 400 characters.',
};
const LOGO_TYPES: Readonly<Record<string, string>> = { 'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp' };
const LOGO_MAX_BYTES = 1_000_000;

/** White-label franchises: the name, logo and LINE account the apps show, the invite messages (used by invitation campaigns), and a read-only view of the franchise area. */
export default function FranchiseBrand() {
  const client = getClient();
  const scope = useStyleScope('franchise');
  const id = scope.franchiseId;
  const row = useLoad<BrandRow>(async () => (client && id ? client.from('franchises').select('name, display_name, logo_path, line_handle, invite_template_en, territory').eq('id', id).single() : { data: null, error: { message: 'not connected' } }), scope.ready, id);
  const [form, setForm] = useState<BrandDraft | null>(null);
  // The invite message in every language except English (Thai included). It starts with the Thai the franchise already has.
  const [texts, setTexts] = useState<Texts>({});
  const [problem, setProblem] = useState<string | null>(null);
  const [logoProblem, setLogoProblem] = useState<string | null>(null);
  const save = useAction();
  const logo = useAction();
  useEffect(() => { if (row.data) { setForm(toBrandDraft(row.data)); setTexts({}); } }, [row.data]);
  const set = (patch: Partial<BrandDraft>) => setForm((f) => (f ? { ...f, ...patch } : f));
  const ring = parseTerritory(row.data?.territory) ?? [];
  const logoUrl = client && row.data?.logo_path ? client.storage.from('franchise-logos').getPublicUrl(row.data.logo_path).data.publicUrl : null;

  const submit = () => {
    if (!client || !id || !form) return;
    const parsed = parseBrandDraft(form);
    if (!parsed.ok) { setProblem(PROBLEMS[parsed.problem]); return; }
    const tooLong = tooLongProblem(texts, () => 400);
    if (tooLong) { setProblem(tooLong); return; }
    setProblem(null);
    void save.run(async () => {
      const r = await client.rpc('set_franchise_brand', { p_franchise: id, ...parsed.args });
      if (r.error) return r;
      const extra = await saveExtraTexts('franchise', id, texts);
      return extra ? { ...r, error: { message: extra } } : r;
    }, 'Saved. The apps show the new name and LINE account the next time they open the Account tab or Help.', row.reload);
  };
  const upload = (file: File | undefined) => {
    if (!client || !id || !file) return;
    const ext = LOGO_TYPES[file.type];
    if (!ext) { setLogoProblem('Use a PNG, JPG or WebP picture.'); return; }
    if (file.size > LOGO_MAX_BYTES) { setLogoProblem('The picture is too large. Keep it under 1 MB.'); return; }
    setLogoProblem(null);
    const path = `${id}/logo-${Date.now()}.${ext}`;
    void logo.run(async () => {
      const up = await client.storage.from('franchise-logos').upload(path, file, { contentType: file.type });
      if (up.error) return { error: up.error };
      return client.rpc('set_franchise_logo', { p_franchise: id, p_path: path });
    }, 'Logo saved.', row.reload);
  };
  const removeLogo = () => { if (client && id) void logo.run(() => client.rpc('set_franchise_logo', { p_franchise: id, p_path: null }), 'Logo removed.', row.reload); };

  return (
    <Shell area="franchise" title="Brand">
      {scope.picker}
      {scope.blocked}
      {scope.ready ? (
        <>
          <Card title="Name and LINE account">
            <Muted>Customers and vendors in {scope.label || 'your franchise'} see "name, powered by lelelolo" on their Account tab, and a Chat on LINE button in Help when a LINE account is set.</Muted>
            {row.error ? <Notice kind="error">{row.error}</Notice> : null}
            {form ? (
              <>
                <Row>
                  <Field kind="name" label="Display name" value={form.displayName} onChange={(v) => set({ displayName: v })} maxLength={60} />
                  <Field label="LINE Official Account" value={form.lineHandle} onChange={(v) => set({ lineHandle: v })} placeholder="@myshop" maxLength={41} />
                </Row>
                <H2>Invite messages</H2>
                <Muted>Used by invitation campaigns to invite local vendors. Leave empty to use the platform's wording.</Muted>
                <Field label="English" value={form.inviteEn} onChange={(v) => set({ inviteEn: v })} maxLength={400} />
                <TranslationEditor franchiseId={id} entity="franchise" itemId={id!} english={{ title: '', body: form.inviteEn }} texts={texts} onTexts={setTexts} disabled={save.busy}
                  fields={['body']} labels={{ title: 'Title', body: 'Invite message' }} hint="Other languages. Choose a language, then write the invite message in it. Use {name} and {link}. Every language is optional." />
                {problem ? <Notice kind="error">{problem}</Notice> : null}
                {save.message ? <Notice kind={save.message.kind}>{save.message.text}</Notice> : null}
                <Row><Button label={save.busy ? 'Saving…' : 'Save'} onClick={submit} disabled={save.busy} /></Row>
              </>
            ) : <Muted>Loading…</Muted>}
          </Card>
          <Card title="Logo">
            <Muted>A square PNG, JPG or WebP picture under 1 MB. It shows next to your name in the apps.</Muted>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            {logoUrl ? <img src={logoUrl} alt="Current logo" width={96} height={96} style={{ objectFit: 'contain' }} /> : <Muted>No logo yet.</Muted>}
            <label style={{ ...textStyles.body, color: themeVar.text, display: 'flex', flexDirection: 'column', gap: spacing.xs }}>
              <span>Choose a picture</span>
              <input type="file" accept="image/png,image/jpeg,image/webp" disabled={logo.busy} onChange={(e) => { upload(e.target.files?.[0]); e.target.value = ''; }} />
            </label>
            {logoProblem ? <Notice kind="error">{logoProblem}</Notice> : null}
            {logo.message ? <Notice kind={logo.message.kind}>{logo.message.text}</Notice> : null}
            <Row><Button label="Remove logo" variant="secondary" onClick={removeLogo} disabled={logo.busy || !row.data?.logo_path} /></Row>
          </Card>
          <Card title="Your area">
            <Muted>{ring.length > 0 ? 'The area where people join your franchise. The Master draws and changes it.' : 'The Master has not drawn your area yet.'}</Muted>
            {ring.length > 0 ? <TerritoryMap points={ring} height={300} /> : null}
          </Card>
        </>
      ) : null}
    </Shell>
  );
}
