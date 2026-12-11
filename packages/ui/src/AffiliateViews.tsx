import { useCallback, useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, fontWeights, spacing } from '@lelelolo/tokens';
import {
  affiliateShareText, emptyPayoutDetails, formatBaht, payoutDetailsProblem,
  type AffiliateSummary, type PayoutDetailsDraft, type PayoutDetailsProblem,
} from '@lelelolo/types';
import { Button } from './Button';
import { Card } from './Card';
import { EmptyState, SectionHeader, StatRow } from './HomeViews';
import { shareText } from './RewardViews';
import { TextField } from './TextField';
import { ToggleSwitch } from './ToggleSwitch';

type Outcome<T> = { ok: true; data: T } | { ok: false; message: string };
/** What the panel needs; both apps pass their affiliate API (packages/supabase createAffiliateApi). */
export type AffiliateActions = {
  summary: () => Promise<Outcome<AffiliateSummary>>;
  apply: () => Promise<Outcome<string>>;
  useCode: (code: string) => Promise<Outcome<null>>;
  myReferralCode: () => Promise<Outcome<string | null>>;
  savePayoutDetails: (d: PayoutDetailsDraft) => Promise<Outcome<null>>;
};

const Note = ({ text, danger = false }: { text: string; danger?: boolean }) => (
  <Text accessibilityLiveRegion="polite" style={{ color: danger ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{text}</Text>
);
const PROBLEM_KEY = { name: 'aff.pay.badName', number: 'aff.pay.badNumber', bank: 'aff.pay.badBank', taxId: 'aff.pay.badTaxId' } as const satisfies Record<PayoutDetailsProblem, string>;

/** Providers whose shop is not approved yet: enter the affiliate code they were given (once). Shows the code once used. */
const ReferralCodeCard = ({ actions }: { actions: AffiliateActions }) => {
  const t = useT();
  const [used, setUsed] = useState<string | null | undefined>(undefined);
  const [typed, setTyped] = useState('');
  const [note, setNote] = useState<{ text: string; bad: boolean } | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { let alive = true; void actions.myReferralCode().then((r) => { if (alive) setUsed(r.ok ? r.data : null); }); return () => { alive = false; }; }, [actions]);
  if (used === undefined) return null;
  if (used) return <Card><Note text={t('aff.code.used', { code: used })} /></Card>;
  const submit = async () => {
    setBusy(true);
    const r = await actions.useCode(typed);
    setBusy(false);
    if (!r.ok) { setNote({ text: r.message, bad: true }); return; }
    setUsed(typed.trim().toUpperCase());
    setNote(null);
  };
  return (
    <Card>
      <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: fontWeights.bold }}>{t('aff.code.title')}</Text>
      <Note text={t('aff.code.help')} />
      <TextField label={t('aff.code.label')} value={typed} onChangeText={setTyped} maxLength={12} />
      {note ? <Note text={note.text} danger={note.bad} /> : null}
      <Button label={busy ? t('common.sending') : t('aff.code.submit')} disabled={busy || typed.trim().length < 6} onPress={() => { void submit(); }} />
    </Card>
  );
};

/** Where the affiliate's money goes. The stored numbers are never shown back; saving replaces them. */
const PayoutDetailsCard = ({ actions, saved, onSaved }: { actions: AffiliateActions; saved: boolean; onSaved: () => void }) => {
  const t = useT();
  const [d, setD] = useState<PayoutDetailsDraft>(emptyPayoutDetails);
  const [note, setNote] = useState<{ text: string; bad: boolean } | null>(null);
  const [busy, setBusy] = useState(false);
  const problem = payoutDetailsProblem(d);
  const save = async () => {
    if (problem) { setNote({ text: t(PROBLEM_KEY[problem]), bad: true }); return; }
    setBusy(true);
    const r = await actions.savePayoutDetails(d);
    setBusy(false);
    if (!r.ok) { setNote({ text: r.message, bad: true }); return; }
    setNote({ text: t('aff.pay.saved'), bad: false });
    setD(emptyPayoutDetails);
    onSaved();
  };
  return (
    <Card>
      <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: fontWeights.bold }}>{t('aff.pay.title')}</Text>
      <Note text={saved ? t('aff.pay.haveSaved') : t('aff.pay.help')} />
      <ToggleSwitch label={d.method === 'bank' ? t('aff.pay.bank') : t('aff.pay.promptpay')} value={d.method === 'bank'} onValueChange={(on) => setD({ ...d, method: on ? 'bank' : 'promptpay' })} />
      <TextField label={t('aff.pay.name')} value={d.accountName} onChangeText={(v) => setD({ ...d, accountName: v })} maxLength={100} />
      <TextField label={d.method === 'bank' ? t('aff.pay.accountNumber') : t('aff.pay.promptpayNumber')} value={d.accountNumber} onChangeText={(v) => setD({ ...d, accountNumber: v })} keyboardType="number-pad" maxLength={30} />
      {d.method === 'bank' ? <TextField label={t('aff.pay.bankName')} value={d.bankName} onChangeText={(v) => setD({ ...d, bankName: v })} maxLength={60} /> : null}
      <TextField label={t('aff.pay.taxId')} value={d.taxId} onChangeText={(v) => setD({ ...d, taxId: v })} keyboardType="number-pad" maxLength={17} />
      {note ? <Note text={note.text} danger={note.bad} /> : null}
      <Button label={busy ? t('common.sending') : t('aff.pay.save')} disabled={busy} onPress={() => { void save(); }} />
    </Card>
  );
};

/** The affiliate program screen: apply, share your code, see sign-ups and earnings, payouts and payout details. */
export const AffiliatePanel = ({ actions, canUseCode }: { actions: AffiliateActions; canUseCode: boolean }) => {
  const t = useT();
  const [s, setS] = useState<AffiliateSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    const r = await actions.summary();
    if (r.ok) { setS(r.data); setError(null); } else setError(r.message);
  }, [actions]);
  useEffect(() => { void load(); }, [load]);
  const apply = async () => {
    setBusy(true);
    const r = await actions.apply();
    setBusy(false);
    if (r.ok) await load(); else setError(r.message);
  };

  return (
    <>
      {canUseCode ? <ReferralCodeCard actions={actions} /> : null}
      {error ? <Note text={error} danger /> : null}
      {s === null && !error ? <Note text={t('common.loading')} /> : null}
      {s?.status === 'none' ? <EmptyState title={t('aff.title')} help={t('aff.intro')} actionLabel={busy ? t('common.sending') : t('aff.apply')} onAction={() => { if (!busy) void apply(); }} /> : null}
      {s && s.status !== 'none' ? (
        <>
          <Card>
            <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('aff.yourCode')}</Text>
            <Text selectable accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: fontWeights.bold, letterSpacing: spacing.xs / 2 }}>{s.code}</Text>
            {s.status === 'waiting' ? <Note text={t('aff.waiting')} /> : null}
            {s.status === 'approved' && s.link ? <Text selectable style={{ color: colors.primaryInk, fontSize: fontSizes.body }}>{s.link}</Text> : null}
            {s.status === 'approved' ? <Button label={t('aff.share')} onPress={() => { void shareText(affiliateShareText(s.code, s.link, t('aff.shareIntro'))); }} /> : null}
          </Card>
          {s.status === 'approved' ? (
            <View style={{ gap: spacing.md }}>
              <SectionHeader title={t('aff.earnings')} />
              <StatRow stats={[
                { label: t('aff.pending', { days: s.refundWindowDays }), value: formatBaht(s.pendingMinor) },
                { label: t('aff.approved'), value: formatBaht(s.approvedMinor) },
                { label: t('aff.paid'), value: formatBaht(s.paidMinor) },
              ]} />
              <Note text={t('aff.signups', { providers: s.providers, franchises: s.franchises })} />
              <Note text={t('aff.howItWorks')} />
              {s.payouts.length > 0 ? <SectionHeader title={t('aff.payouts')} /> : null}
              {s.payouts.map((p) => (
                <Card key={p.period}>
                  <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: fontWeights.semibold }}>{p.period} · {formatBaht(p.netMinor)}</Text>
                  <Note text={t(p.status === 'paid' ? 'aff.payout.paid' : 'aff.payout.due', { gross: formatBaht(p.grossMinor), tax: formatBaht(p.withholdingMinor) })} />
                </Card>
              ))}
              <PayoutDetailsCard actions={actions} saved={s.hasPayoutDetails} onSaved={() => { void load(); }} />
            </View>
          ) : null}
        </>
      ) : null}
    </>
  );
};
