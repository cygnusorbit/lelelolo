import { useCallback, useEffect, useState } from 'react';
import { AppState, Share, Text, View } from 'react-native';
import { useLocale, useT } from '@lelelolo/i18n';
import { colors, fontSizes, fontWeights, radius, sizes, spacing } from '@lelelolo/tokens';
import { badgeName, emptyProgress, formatBaht, levelFraction, rewardReasonKey, type BadgeView, type HandymanDraft, type HandymanInviteView, type Progress, type RewardView, type RewardsActions } from '@lelelolo/types';
import { AppIcon, isIconName } from './AppIcon';
import { Button } from './Button';
import { Card } from './Card';
import { TextField } from './TextField';

type Outcome<T> = { ok: true; data: T } | { ok: false; message: string };
const Note = ({ text, danger = false }: { text: string; danger?: boolean }) => (
  <Text accessibilityLiveRegion="polite" style={{ color: danger ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{text}</Text>
);

/** Coins, held coins, level and a bar showing how far to the next level. */
export const ProgressCard = ({ progress }: { progress: Progress }) => {
  const t = useT();
  return (
    <Card>
      <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: '700' }}>{t('rewards.coins', { n: progress.coins })}</Text>
      {progress.coinsValueMinor !== null ? <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: fontWeights.semibold }}>{t('rewards.value', { amount: formatBaht(progress.coinsValueMinor) })}</Text> : null}
      {progress.pendingCoins > 0 ? <Note text={t('rewards.pending', { n: progress.pendingCoins })} /> : null}
      <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '600' }}>{t('rewards.level', { n: progress.level })}</Text>
      <View accessibilityRole="progressbar" accessibilityValue={{ min: 0, max: 100, now: Math.round(levelFraction(progress) * 100) }} style={{ height: spacing.sm, borderRadius: radius.md, backgroundColor: colors.border, overflow: 'hidden' }}>
        <View style={{ width: `${Math.round(levelFraction(progress) * 100)}%`, height: spacing.sm, backgroundColor: colors.primary }} />
      </View>
      <Note text={t('rewards.xp', { xp: progress.xp, next: progress.xpForNextLevel })} />
    </Card>
  );
};

/** Badges the person has earned, newest first, as small chips with the badge's icon. */
export const BadgeList = ({ badges }: { badges: readonly BadgeView[] }) => {
  const { locale } = useLocale();
  return (
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
      {badges.map((b) => (
        <View key={b.code} accessible accessibilityLabel={badgeName(b, locale)} style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs, paddingHorizontal: spacing.md, minHeight: sizes.rowIcon, borderRadius: radius.pill, backgroundColor: colors.primarySoft }}>
          <AppIcon name={isIconName(b.icon) ? b.icon : 'ribbon'} color={colors.primaryInk} />
          <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: fontWeights.medium }}>{badgeName(b, locale)}</Text>
        </View>
      ))}
    </View>
  );
};

/** One line per ledger entry, newest first. Held and taken-back rewards say so. */
export const RewardRows = ({ rewards }: { rewards: readonly RewardView[] }) => {
  const t = useT();
  if (rewards.length === 0) return <Note text={t('rewards.none')} />;
  return (
    <View style={{ gap: spacing.sm }}>
      {rewards.map((r) => (
        <Card key={r.id}>
          <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '600' }}>{t(rewardReasonKey(r.action))}</Text>
          <Text style={{ color: r.status === 'reversed' ? colors.textMuted : colors.text, fontSize: fontSizes.body }}>{t('rewards.coins', { n: r.amount })}{r.xp > 0 ? ` · ${t('rewards.popup.xp', { n: r.xp })}` : ''}</Text>
          {r.status === 'pending' && r.releaseAtMs !== null ? <Note text={t('rewards.status.pending', { date: new Date(r.releaseAtMs).toLocaleDateString() })} /> : null}
          {r.status === 'reversed' ? <Note text={t('rewards.status.reversed')} danger /> : null}
        </Card>
      ))}
    </View>
  );
};

/** Progress and history together: the body of the Rewards screen. */
export const RewardsPanel = ({ actions }: { actions: RewardsActions }) => {
  const t = useT();
  const [progress, setProgress] = useState<Progress>(emptyProgress);
  const [rewards, setRewards] = useState<RewardView[]>([]);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let alive = true;
    void (async () => {
      const [p, h] = await Promise.all([actions.progress(), actions.history()]);
      if (!alive) return;
      if (p.ok) setProgress(p.data);
      if (h.ok) setRewards(h.data);
      const bad = [p, h].find((r) => !r.ok);
      setError(bad && !bad.ok ? bad.message : null);
    })();
    return () => { alive = false; };
  }, [actions]);
  return (
    <>
      {error ? <Note text={error} danger /> : null}
      <ProgressCard progress={progress} />
      {progress.badges.length > 0 ? <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: fontWeights.bold }}>{t('rewards.badges')}</Text> : null}
      {progress.badges.length > 0 ? <BadgeList badges={progress.badges} /> : null}
      <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{t('rewards.history')}</Text>
      <RewardRows rewards={rewards} />
    </>
  );
};

/** Put once near the top of an app. When new rewards have landed it shows a short banner; closing it marks them as seen. Checks again whenever the app comes back to the front. */
export const RewardPopupHost = ({ actions }: { actions: RewardsActions | null }) => {
  const t = useT();
  const [fresh, setFresh] = useState<RewardView[]>([]);
  const check = useCallback(async () => {
    if (!actions) return;
    const r = await actions.unseen();
    if (r.ok && r.data.length > 0) setFresh(r.data);
  }, [actions]);
  useEffect(() => {
    void check();
    const sub = AppState.addEventListener('change', (s) => { if (s === 'active') void check(); });
    return () => sub.remove();
  }, [check]);
  if (!actions || fresh.length === 0) return null;
  const coins = fresh.reduce((n, r) => n + r.amount, 0);
  const xp = fresh.reduce((n, r) => n + r.xp, 0);
  const close = () => { const ids = fresh.map((r) => r.id); setFresh([]); void actions.markSeen(ids); };
  return (
    <View accessibilityLiveRegion="polite" style={{ position: 'absolute', top: spacing.xl, left: spacing.lg, right: spacing.lg, zIndex: 10 }}>
      <Card>
        <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{t('rewards.popup.title')}</Text>
        {coins > 0 ? <Text style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: '700' }}>{t('rewards.popup.amount', { n: coins })}</Text> : null}
        {xp > 0 ? <Note text={t('rewards.popup.xp', { n: xp })} /> : null}
        <Note text={fresh.map((r) => t(rewardReasonKey(r.action))).join(', ')} />
        <Button label={t('rewards.popup.close')} onPress={close} />
      </Card>
    </View>
  );
};

/** Opens the phone's share sheet; when sharing is not available the text simply stays on screen. */
export const shareText = async (message: string): Promise<void> => { try { await Share.share({ message }); } catch { /* sharing is not available here; the code stays on screen */ } };

/** Provider: your invite code, to share; and a box to enter a code you were given. */
export const VendorInviteCard = ({ loadCode, redeem }: { loadCode: () => Promise<Outcome<string>>; redeem: (code: string) => Promise<Outcome<{ kind: 'vendor' | 'handyman'; draft: { name: string; service: string } | null }>> }) => {
  const t = useT();
  const [code, setCode] = useState<string | null>(null);
  const [typed, setTyped] = useState('');
  const [note, setNote] = useState<{ text: string; bad: boolean } | null>(null);
  useEffect(() => { let alive = true; void loadCode().then((r) => { if (alive && r.ok) setCode(r.data); }); return () => { alive = false; }; }, [loadCode]);
  const submit = async () => {
    const r = await redeem(typed);
    if (!r.ok) { setNote({ text: r.message, bad: true }); return; }
    setNote({ text: r.data.draft ? t('invite.redeem.draft', r.data.draft) : t('invite.redeem.ok'), bad: false });
    setTyped('');
  };
  return (
    <>
      <Card>
        <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{t('invite.vendor.title')}</Text>
        <Note text={t('invite.vendor.help')} />
        {code ? (
          <>
            <Text accessibilityLabel={t('invite.yourCode')} selectable style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: '700', letterSpacing: spacing.xs }}>{code}</Text>
            <Button label={t('invite.share')} variant="secondary" onPress={() => { void shareText(t('invite.vendor.share', { code })); }} />
          </>
        ) : null}
      </Card>
      <Card>
        <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{t('invite.redeem.title')}</Text>
        <TextField label={t('invite.redeem.label')} value={typed} onChangeText={setTyped} maxLength={8} />
        <Button label={t('invite.redeem.go')} variant="secondary" disabled={typed.trim() === ''} onPress={() => { void submit(); }} />
        {note ? <Note text={note.text} danger={note.bad} /> : null}
      </Card>
    </>
  );
};

/** Customer: "Invite your handyman". Creates an invite code and opens the share sheet with a ready message. */
export const HandymanInviteCard = ({ create, list }: { create: (draft: HandymanDraft) => Promise<Outcome<string>>; list: () => Promise<Outcome<HandymanInviteView[]>> }) => {
  const t = useT();
  const [draft, setDraft] = useState<HandymanDraft>({ name: '', phone: '', service: '' });
  const [invites, setInvites] = useState<HandymanInviteView[]>([]);
  const [note, setNote] = useState<{ text: string; bad: boolean } | null>(null);
  const reload = useCallback(async () => { const r = await list(); if (r.ok) setInvites(r.data); }, [list]);
  useEffect(() => { void reload(); }, [reload]);
  const send = async () => {
    const r = await create(draft);
    if (!r.ok) { setNote({ text: r.message, bad: true }); return; }
    setNote({ text: t('invite.handyman.sent', { name: draft.name.trim() }), bad: false });
    await shareText(t('invite.handyman.share', { name: draft.name.trim(), code: r.data }));
    setDraft({ name: '', phone: '', service: '' });
    await reload();
  };
  return (
    <>
      <Card>
        <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{t('invite.handyman.title')}</Text>
        <Note text={t('invite.handyman.help')} />
        <TextField label={t('invite.handyman.name')} value={draft.name} onChangeText={(v) => setDraft({ ...draft, name: v })} maxLength={60} />
        <TextField label={t('invite.handyman.phone')} value={draft.phone} onChangeText={(v) => setDraft({ ...draft, phone: v })} keyboardType="phone-pad" maxLength={20} />
        <TextField label={t('invite.handyman.service')} value={draft.service} onChangeText={(v) => setDraft({ ...draft, service: v })} maxLength={60} />
        <Button label={t('invite.handyman.send')} onPress={() => { void send(); }} />
        {note ? <Note text={note.text} danger={note.bad} /> : null}
      </Card>
      {invites.length > 0 ? (
        <Card>
          <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{t('invite.handyman.list')}</Text>
          {invites.map((i) => <Note key={i.code} text={`${i.name} · ${i.service} · ${t(`invite.status.${i.status}`)}`} />)}
        </Card>
      ) : null}
    </>
  );
};

/** After a finished order, either side can tell the team something went wrong. */
export const DisputeCard = ({ onOpen }: { onOpen: (reason: string) => Promise<{ ok: boolean; message?: string }> }) => {
  const t = useT();
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<{ text: string; bad: boolean } | null>(null);
  const send = async () => {
    if (busy) return;
    setBusy(true);
    const r = await onOpen(reason.trim());
    setBusy(false);
    if (r.ok) { setNote({ text: t('trust.dispute.sent'), bad: false }); setReason(''); } else setNote({ text: r.message ?? '', bad: true });
  };
  return (
    <Card>
      <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '600' }}>{t('trust.dispute.title')}</Text>
      <Note text={t('trust.dispute.help')} />
      <TextField label={t('trust.dispute.reason')} value={reason} onChangeText={setReason} multiline maxLength={500} />
      <Button label={t('trust.dispute.send')} variant="secondary" disabled={busy || reason.trim().length < 3} onPress={() => { void send(); }} />
      {note ? <Note text={note.text} danger={note.bad} /> : null}
    </Card>
  );
};
