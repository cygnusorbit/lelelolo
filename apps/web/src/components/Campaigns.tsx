'use client';
import { useEffect, useState } from 'react';
import QRCode from 'qrcode';
import {
  CampaignRowSchema, CampaignSettingsSchema, FunnelSchema, QueuedMessageSchema, UploadResultSchema, batchPeople, inviteLink, parseCampaignDraft, parsePeople, queueToCsv, stagePercent, sumUploads,
  type CampaignChannel, type CampaignRow, type CampaignSettings, type Funnel, type QueuedMessage, type UploadResult,
} from '@lelelolo/types';
import { colors, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';
import { getClient } from '../lib/supabase';
import { useFranchisePick } from '../lib/useFranchisePick';
import { useAction, useLoad } from '../lib/useLoad';
import { Button, Card, Field, Muted, Notice, Row, Select, Switch, Table } from './ui';
import { themeVar } from '../lib/webTheme';

const CHANNELS: readonly { value: CampaignChannel; label: string }[] = [{ value: 'sms', label: 'SMS' }, { value: 'line', label: 'LINE' }, { value: 'email', label: 'Email' }];
const CHANNEL_NAME: Readonly<Record<string, string>> = { sms: 'SMS', line: 'LINE', email: 'Email', poster: 'Poster' };
const STEP_NAME: Readonly<Record<string, string>> = { invite: 'Invitation', reminder: 'Reminder', nudge: 'Finish setup', live: 'You are live', tip: 'First tip' };
const FORM_PROBLEM = { name: 'Give the campaign a name of up to 80 characters.', template: 'The message can be up to 400 characters.' } as const;
const SETTING_FIELDS: readonly { key: keyof Omit<CampaignSettings, 'link_base'>; label: string; max: number }[] = [
  { key: 'cap_per_30_days', label: 'Messages per person in 30 days', max: 20 },
  { key: 'reminder_after_days', label: 'Reminder after (days)', max: 30 },
  { key: 'nudge_after_days', label: 'Finish-setup nudge after (days)', max: 30 },
];

const download = (name: string, text: string) => {
  const url = URL.createObjectURL(new Blob([text], { type: 'text/csv;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url; a.download = name; a.click();
  URL.revokeObjectURL(url);
};

const FunnelRow = ({ campaign }: { campaign: CampaignRow }) => {
  const client = getClient();
  const funnel = useLoad<Funnel>(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const r = await client.rpc('campaign_funnel', { p_campaign: campaign.id });
    const parsed = FunnelSchema.safeParse(r.data);
    return r.error ? { data: null, error: r.error } : { data: parsed.success ? parsed.data : null, error: parsed.success ? null : { message: 'unexpected' } };
  }, true, campaign.id);
  const f = funnel.data;
  const poster = campaign.channel === 'poster';
  if (!f) return <Muted>{funnel.error ?? 'Loading…'}</Muted>;
  return (
    <Muted>
      {poster ? `${f.scans} scans` : `${f.people} people, ${f.invited} invited, ${f.opened} opened`} · {f.signed_up} signed up ({stagePercent(f.signed_up, poster ? f.scans : f.invited)}%) · {f.approved} approved · {f.first_job} first job · {f.active_30_days} active after 30 days
      {poster ? '' : ` · ${f.opted_out} stopped · ${f.waiting} waiting to send`}
    </Muted>
  );
};

const Poster = ({ link, label }: { link: string; label: string }) => {
  const [qr, setQr] = useState<string | null>(null);
  useEffect(() => {
    let alive = true;
    void QRCode.toString(link, { type: 'svg', margin: 1, errorCorrectionLevel: 'M' }).then((svg) => { if (alive) setQr(`data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`); });
    return () => { alive = false; };
  }, [link]);
  return (
    <Row>
      {qr ? <img src={qr} alt={`QR code for ${label}`} width={sizes.photo} height={sizes.photo} /> : null}
      <div style={{ ...textStyles.body, color: themeVar.text, display: 'flex', flexDirection: 'column', gap: spacing.xs }}>
        <strong>{label}</strong>
        <span style={{ wordBreak: 'break-all' }}>{link}</span>
        {qr ? <a href={qr} download={`lelelolo-${label.replace(/[^A-Za-z0-9]+/g, '-')}.svg`}>Download QR code</a> : null}
      </div>
    </Row>
  );
};

/** Invitation campaigns for one franchise (the Master picks the franchise and also sets the platform numbers). Sending is by hand for now. */
export const Campaigns = ({ master }: { master: boolean }) => {
  const client = getClient();
  const { franchiseId, picker } = useFranchisePick();
  const settings = useLoad<CampaignSettings>(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const r = await client.from('campaign_settings').select('link_base, cap_per_30_days, reminder_after_days, nudge_after_days').maybeSingle();
    const parsed = CampaignSettingsSchema.safeParse(r.data);
    return r.error ? { data: null, error: r.error } : { data: parsed.success ? parsed.data : null, error: parsed.success ? null : { message: 'unexpected' } };
  });
  const campaigns = useLoad<CampaignRow[]>(async () => {
    if (!client || !franchiseId) return { data: null, error: { message: 'not connected' } };
    const r = await client.from('invite_campaigns').select('id, franchise_id, name, channel, language, status, send_at, created_at').eq('franchise_id', franchiseId).order('created_at', { ascending: false });
    const parsed = CampaignRowSchema.array().safeParse(r.data);
    return r.error ? { data: null, error: r.error } : { data: parsed.success ? parsed.data : null, error: parsed.success ? null : { message: 'unexpected' } };
  }, franchiseId !== null, franchiseId);
  const queue = useLoad<QueuedMessage[]>(async () => {
    if (!client || !franchiseId) return { data: null, error: { message: 'not connected' } };
    const r = await client.from('campaign_messages').select('id, campaign_id, step, channel, contact, body, due_at').eq('franchise_id', franchiseId).eq('status', 'queued').lte('due_at', new Date().toISOString()).order('due_at').limit(200);
    const parsed = QueuedMessageSchema.array().safeParse(r.data);
    return r.error ? { data: null, error: r.error } : { data: parsed.success ? parsed.data : null, error: parsed.success ? null : { message: 'unexpected' } };
  }, franchiseId !== null, franchiseId);
  const base = settings.data?.link_base ?? '';
  const reloadAll = async () => { await Promise.all([campaigns.reload(), queue.reload()]); };

  // New campaign
  const [name, setName] = useState('');
  const [channel, setChannel] = useState<CampaignChannel>('sms');
  const [language, setLanguage] = useState('th');
  const languages = useLoad<{ code: string; name_en: string }[]>(async () => (client ? client.from('languages').select('code, name_en').eq('active', true).order('position') : { data: null, error: { message: 'not connected' } }));
  const languageName = (code: string) => (languages.data ?? []).find((l) => l.code === code)?.name_en ?? code;
  const [template, setTemplate] = useState('');
  const [sendAt, setSendAt] = useState('');
  const [formProblem, setFormProblem] = useState<string | null>(null);
  const create = useAction();
  const submitCampaign = () => {
    if (!client || !franchiseId) return;
    const parsed = parseCampaignDraft({ name, channel, language, template, sendAt });
    if (!parsed.ok) { setFormProblem(FORM_PROBLEM[parsed.problem]); return; }
    setFormProblem(null);
    void create.run(() => client.rpc('create_campaign', { p_franchise: franchiseId, ...parsed.args }), 'Campaign created. Add people below.', async () => { setName(''); setTemplate(''); await reloadAll(); });
  };

  // People upload
  const [target, setTarget] = useState('');
  const [pasted, setPasted] = useState('');
  const [consentSource, setConsentSource] = useState('');
  const [consent, setConsent] = useState(false);
  const [result, setResult] = useState<{ counts: UploadResult; badLines: number } | null>(null);
  const [uploadProblem, setUploadProblem] = useState<string | null>(null);
  const upload = useAction();
  const open = (campaigns.data ?? []).filter((c) => c.status === 'active' && c.channel !== 'poster');
  const targetId = open.some((c) => c.id === target) ? target : open[0]?.id ?? '';
  const targetCampaign = open.find((c) => c.id === targetId) ?? null;
  const submitPeople = () => {
    if (!client || !targetCampaign) return;
    if (!consent) { setUploadProblem('Turn on the switch to confirm these people agreed to be contacted.'); return; }
    const read = parsePeople(targetCampaign.channel as CampaignChannel, pasted);
    if (read.people.length === 0) { setUploadProblem('No usable contacts found. Put one person per line: name, contact.'); return; }
    setUploadProblem(null);
    void upload.run(async () => {
      const done: UploadResult[] = [];
      for (const rows of batchPeople(read.people)) {
        const r = await client.rpc('add_campaign_recipients', { p_campaign: targetCampaign.id, p_rows: rows, p_consent_source: consentSource.trim() });
        const parsed = UploadResultSchema.safeParse(r.data);
        if (r.error) return { error: r.error };
        if (parsed.success) done.push(parsed.data);
      }
      setResult({ counts: sumUploads(done), badLines: read.problems.length });
      return { error: null };
    }, 'List uploaded.', async () => { setPasted(''); await reloadAll(); });
  };
  const readFile = async (file: File | undefined) => { if (file) setPasted(await file.text()); };

  // Queue
  const [picked, setPicked] = useState<readonly string[]>([]);
  const send = useAction();
  const ready = queue.data ?? [];
  const markSent = (ids: readonly string[]) => { if (client && ids.length > 0) void send.run(() => client.rpc('mark_messages_sent', { p_ids: ids }), 'Marked as sent. Follow-ups are scheduled automatically.', async () => { setPicked([]); await reloadAll(); }); };

  // Stop, do not contact, posters, settings
  const stop = useAction();
  const dnc = useAction();
  const [dncContact, setDncContact] = useState('');
  const poster = useAction();
  const [posterName, setPosterName] = useState('');
  const [form, setForm] = useState<{ link_base: string; cap_per_30_days: string; reminder_after_days: string; nudge_after_days: string } | null>(null);
  const [settingsProblem, setSettingsProblem] = useState<string | null>(null);
  const saveSettings = useAction();
  useEffect(() => { if (settings.data) setForm({ link_base: settings.data.link_base, cap_per_30_days: String(settings.data.cap_per_30_days), reminder_after_days: String(settings.data.reminder_after_days), nudge_after_days: String(settings.data.nudge_after_days) }); }, [settings.data]);
  const submitSettings = () => {
    if (!client || !form) return;
    const nums = SETTING_FIELDS.map((f) => ({ f, v: form[f.key] }));
    if (nums.some(({ f, v }) => !/^\d+$/.test(v.trim()) || Number(v) < 1 || Number(v) > f.max)) { setSettingsProblem('Each number must be a whole number: messages 1 to 20, days 1 to 30.'); return; }
    setSettingsProblem(null);
    void saveSettings.run(() => client.rpc('set_campaign_settings', { p_link_base: form.link_base.trim(), p_cap: Number(form.cap_per_30_days), p_reminder_days: Number(form.reminder_after_days), p_nudge_days: Number(form.nudge_after_days) }), 'Saved.', settings.reload);
  };
  const posters = (campaigns.data ?? []).filter((c) => c.channel === 'poster');
  const [posterLinks, setPosterLinks] = useState<Readonly<Record<string, string>>>({});
  useEffect(() => {
    if (!client || posters.length === 0) return;
    let alive = true;
    void client.from('invite_recipients').select('campaign_id, token').in('campaign_id', posters.map((p) => p.id)).then(({ data }) => {
      if (!alive || !data) return;
      setPosterLinks(Object.fromEntries((data as { campaign_id: string; token: string }[]).map((r) => [r.campaign_id, r.token])));
    });
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [client, campaigns.data]);

  if (!franchiseId) return <>{picker}<Muted>{campaigns.loading ? 'Loading…' : 'No franchise to show.'}</Muted></>;
  return (
    <>
      {picker}
      <Notice kind="info">Messages are not sent automatically yet. Campaigns queue the messages; you send them with your own SMS, LINE or email tool and mark them as sent. Only contact people who agreed to hear from you.</Notice>
      {settings.error ? <Notice kind="error">{settings.error}</Notice> : null}

      <Card title="New campaign">
        <Row>
          <Field label="Campaign name" value={name} onChange={setName} maxLength={80} placeholder="Hardware shops, March" />
          <Select label="Channel" value={channel} onChange={(v) => setChannel(v as CampaignChannel)} options={CHANNELS} />
          <Select label="Language" value={language} onChange={setLanguage} options={(languages.data ?? [{ code: 'th', name_en: 'Thai' }, { code: 'en', name_en: 'English' }]).map((l) => ({ value: l.code, label: l.name_en }))} />
        </Row>
        <Field label="Message (optional)" value={template} onChange={setTemplate} maxLength={400} placeholder="Hi {name}, join us: {link}" />
        <Muted>Leave the message empty to use your franchise invite message in this language (Brand and LINE), else your English one, else the platform wording. The reminder and later messages are sent in English until they are translated, in any language except Thai. Use {'{name}'} and {'{link}'}; the link and a stop line are always added.</Muted>
        <Field label="Send from (optional)" type="datetime-local" value={sendAt} onChange={setSendAt} />
        {formProblem ? <Notice kind="error">{formProblem}</Notice> : null}
        {create.message ? <Notice kind={create.message.kind}>{create.message.text}</Notice> : null}
        <Row><Button label={create.busy ? 'Creating…' : 'Create campaign'} onClick={submitCampaign} disabled={create.busy} /></Row>
      </Card>

      <Card title="Add people">
        {open.length === 0 ? <Muted>Create a campaign first.</Muted> : (
          <>
            <Select label="Campaign" value={targetId} onChange={setTarget} options={open.map((c) => ({ value: c.id, label: `${c.name} (${CHANNEL_NAME[c.channel] ?? c.channel})` }))} />
            <Field label="Where did these people agree to be contacted?" value={consentSource} onChange={setConsentSource} maxLength={100} placeholder="Trade group sign-up sheet, March 2026" />
            <label style={{ ...textStyles.body, color: themeVar.text, display: 'flex', flexDirection: 'column', gap: spacing.xs }}>
              <span>One person per line: name, contact (a CSV file works too)</span>
              <textarea rows={6} value={pasted} onChange={(e) => setPasted(e.target.value)} style={{ font: 'inherit', padding: spacing.sm, border: `${sizes.borderThin}px solid ${themeVar.line}`, borderRadius: radius.md }} />
              <input type="file" accept=".csv,.txt,text/csv,text/plain" onChange={(e) => { void readFile(e.target.files?.[0]); e.target.value = ''; }} />
            </label>
            <Switch label="These people agreed to be contacted this way" value={consent} onChange={setConsent} />
            {uploadProblem ? <Notice kind="error">{uploadProblem}</Notice> : null}
            {upload.message ? <Notice kind={upload.message.kind}>{upload.message.text}</Notice> : null}
            {result ? <Notice kind="info">{result.counts.added} added · {result.counts.duplicate} already in this campaign · {result.counts.opted_out} asked not to be contacted · {result.counts.over_limit} over the message limit · {result.counts.invalid + result.badLines} not usable</Notice> : null}
            <Row><Button label={upload.busy ? 'Uploading…' : 'Add to campaign'} onClick={submitPeople} disabled={upload.busy} /></Row>
          </>
        )}
      </Card>

      <Card title={`Ready to send (${ready.length})`}>
        <Muted>Copy these into your own SMS, LINE or email tool (or download the file), then mark them as sent so follow-ups can start.</Muted>
        {queue.error ? <Notice kind="error">{queue.error}</Notice> : null}
        <Table
          head={['Send', 'To', 'Message', 'Step']}
          empty="Nothing is waiting to be sent."
          loading={queue.loading}
          rows={ready.map((m) => [
            <Switch key={m.id} label={`Select ${m.contact}`} value={picked.includes(m.id)} onChange={(on) => setPicked((p) => (on ? [...p, m.id] : p.filter((x) => x !== m.id)))} />,
            m.contact, <span key="b" style={{ whiteSpace: 'pre-wrap' }}>{m.body}</span>, STEP_NAME[m.step] ?? m.step,
          ])}
        />
        {send.message ? <Notice kind={send.message.kind}>{send.message.text}</Notice> : null}
        <Row>
          <Button label="Download file" variant="secondary" onClick={() => download('lelelolo-ready-to-send.csv', queueToCsv(ready))} disabled={ready.length === 0} />
          <Button label="Select all" variant="secondary" onClick={() => setPicked(ready.map((m) => m.id))} disabled={ready.length === 0} />
          <Button label={send.busy ? 'Saving…' : `Mark ${picked.length} as sent`} onClick={() => markSent(picked)} disabled={send.busy || picked.length === 0} />
        </Row>
      </Card>

      <Card title="Campaigns">
        {campaigns.error ? <Notice kind="error">{campaigns.error}</Notice> : null}
        {stop.message ? <Notice kind={stop.message.kind}>{stop.message.text}</Notice> : null}
        {(campaigns.data ?? []).filter((c) => c.channel !== 'poster').length === 0 ? <Muted>{campaigns.loading ? 'Loading…' : 'No campaigns yet.'}</Muted> : null}
        {(campaigns.data ?? []).filter((c) => c.channel !== 'poster').map((c) => (
          <div key={c.id} style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, borderTop: `${sizes.borderThin}px solid ${themeVar.line}`, paddingTop: spacing.sm }}>
            <Row><strong>{c.name}</strong><Muted>{CHANNEL_NAME[c.channel] ?? c.channel} · {languageName(c.language)} · {c.status === 'active' ? 'Active' : 'Stopped'}</Muted>
              {c.status === 'active' ? <Button label="Stop campaign" variant="secondary" disabled={stop.busy} onClick={() => { if (client) void stop.run(() => client.rpc('stop_campaign', { p_campaign: c.id }), 'Campaign stopped. Waiting messages were dropped.', reloadAll); }} /> : null}
            </Row>
            <FunnelRow campaign={c} />
          </div>
        ))}
      </Card>

      <Card title="Posters and QR codes">
        <Muted>A poster has its own code. Anyone who scans it opens the partner app (or this website) and the scan, sign-up and first job are counted. No contact details are collected.</Muted>
        <Row>
          <Field label="Poster name" value={posterName} onChange={setPosterName} maxLength={80} placeholder="Market stall, Ari" />
          <Button label={poster.busy ? 'Creating…' : 'Create poster code'} disabled={poster.busy} onClick={() => { if (client) void poster.run(() => client.rpc('create_poster', { p_franchise: franchiseId, p_label: posterName.trim() }), 'Poster code created.', async () => { setPosterName(''); await reloadAll(); }); }} />
        </Row>
        {poster.message ? <Notice kind={poster.message.kind}>{poster.message.text}</Notice> : null}
        {base === '' ? <Notice kind="info">The web address for invitation links is not set yet. {master ? 'Set it below.' : 'Ask the Master to set it.'}</Notice> : null}
        {base !== '' ? posters.map((p) => {
          const token = posterLinks[p.id];
          return token ? <div key={p.id}><Poster link={inviteLink(base, token)} label={p.name} /><FunnelRow campaign={p} /></div> : null;
        }) : null}
        {posters.length === 0 ? <Muted>No posters yet.</Muted> : null}
      </Card>

      <Card title="Do not contact">
        <Muted>Add anyone who asked you, outside the link, to stop. They are blocked from every campaign.</Muted>
        <Row>
          <Field label="Phone, email or LINE ID" value={dncContact} onChange={setDncContact} maxLength={120} />
          <Button label="Add to the list" variant="secondary" disabled={dnc.busy || dncContact.trim() === ''} onClick={() => { if (client) void dnc.run(() => client.rpc('add_do_not_contact', { p_contact: dncContact.trim() }), 'Added. They will not be contacted again.', async () => { setDncContact(''); await reloadAll(); }); }} />
        </Row>
        {dnc.message ? <Notice kind={dnc.message.kind}>{dnc.message.text}</Notice> : null}
      </Card>

      {master && form ? (
        <Card title="Platform settings">
          <Muted>Apply to every franchise. The link address is where invitation pages live, for example https://lelelolo.com (it must serve the /invite page of this website).</Muted>
          <Field kind="url" label="Invitation link address" value={form.link_base} onChange={(v) => setForm({ ...form, link_base: v })} maxLength={200} />
          <Row>
            {SETTING_FIELDS.map((f) => <Field kind="integer" key={f.key} label={f.label} value={form[f.key]} inputMode="numeric" onChange={(v) => setForm({ ...form, [f.key]: v })} />)}
          </Row>
          {settingsProblem ? <Notice kind="error">{settingsProblem}</Notice> : null}
          {saveSettings.message ? <Notice kind={saveSettings.message.kind}>{saveSettings.message.text}</Notice> : null}
          <Row><Button label={saveSettings.busy ? 'Saving…' : 'Save settings'} onClick={submitSettings} disabled={saveSettings.busy} /></Row>
        </Card>
      ) : null}
    </>
  );
};
