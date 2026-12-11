import { useCallback, useEffect, useState } from 'react';
import { Share, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import {
  defaultNotificationPrefs, notificationTimeText, reportReasonLabel, reportReasons,
  type BlockedPerson, type FeedbackKind, type NotificationPrefs, type NotificationView, type PlatformActions, type ReportReason,
} from '@lelelolo/types';
import { Button } from './Button';
import { Card } from './Card';
import { EmptyState } from './HomeViews';
import { confirmAction } from './confirm';
import { TextField } from './TextField';
import { ToggleSwitch } from './ToggleSwitch';

const Heading = ({ text }: { text: string }) => <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '600' }}>{text}</Text>;
const Note = ({ text, danger = false }: { text: string; danger?: boolean }) => (
  <Text accessibilityLiveRegion="polite" style={{ color: danger ? colors.danger : colors.textMuted, fontSize: fontSizes.caption }}>{text}</Text>
);

/** The notification centre: newest first, unread ones stand out. Tapping one opens the order or chat it is about. */
export const NotificationList = ({ items, onOpen, onMarkAll }: { items: readonly NotificationView[] | null; onOpen: (n: NotificationView) => void; onMarkAll: () => void }) => {
  const t = useT();
  if (items === null) return <Note text={t('common.loading')} />;
  if (items.length === 0) return <EmptyState title={t('plat.notif.empty')} help={t('plat.notif.emptyHelp')} />;
  return (
    <View style={{ gap: spacing.md }}>
      {items.some((n) => !n.read) ? <Button label={t('plat.notif.markAll')} variant="secondary" onPress={onMarkAll} /> : null}
      {items.map((n) => (
        <Card key={n.id}>
          <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: n.read ? '400' : '700' }}>{n.title}</Text>
          {n.body !== '' ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{n.body}</Text> : null}
          <Note text={notificationTimeText(n.createdAtMs)} />
          {n.orderId || n.conversationId ? <Button label={t('common.open')} variant="secondary" onPress={() => onOpen(n)} /> : null}
        </Card>
      ))}
    </View>
  );
};

const FAQ_COUNT = 6;
const faqKeys = Array.from({ length: FAQ_COUNT }, (_, i) => i + 1);

/** Notification switches, privacy, blocked people, feedback and help, data copy, and account deletion. The app supplies the actions. */
export const SettingsPanel = ({ actions, screen }: { actions: PlatformActions; screen: string }) => {
  const t = useT();
  const [prefs, setPrefs] = useState<NotificationPrefs>(defaultNotificationPrefs);
  const [analytics, setAnalytics] = useState(false);
  const [blocked, setBlocked] = useState<BlockedPerson[]>([]);
  const [deleting, setDeleting] = useState(false);
  const [kind, setKind] = useState<FeedbackKind>('feedback');
  const [message, setMessage] = useState('');
  const [info, setInfo] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const [p, c, b, d] = await Promise.all([actions.getPrefs(), actions.getConsents(), actions.listBlocks(), actions.deletionStatus()]);
    if (p.ok) setPrefs(p.data);
    if (c.ok) setAnalytics(c.data.analytics);
    if (b.ok) setBlocked(b.data);
    if (d.ok) setDeleting(d.data.status === 'requested');
    const failure = [p, c, b, d].find((r) => !r.ok);
    setError(failure && !failure.ok ? failure.message : null);
  }, [actions]);
  useEffect(() => { void load(); }, [load]);

  const run = async (job: () => Promise<{ ok: boolean; message?: string }>, done?: () => void) => {
    if (busy) return;
    setBusy(true); setError(null); setInfo(null);
    const r = await job();
    setBusy(false);
    if (r.ok) done?.(); else setError(r.message ?? null);
  };

  const changePref = (key: keyof NotificationPrefs, value: boolean) => {
    const before = prefs;
    setPrefs({ ...prefs, [key]: value });
    void (async () => {
      setError(null);
      const r = await actions.setPrefs({ ...before, [key]: value });
      if (!r.ok) { setPrefs(before); setError(r.message); }
    })();
  };

  const exportData = () => run(async () => {
    const r = await actions.exportData();
    if (r.ok) await Share.share({ message: r.data });
    return r.ok ? { ok: true } : { ok: false, message: r.message };
  });

  const askDelete = async () => {
    if (!(await confirmAction(t('plat.delete.ask'), t('plat.delete.body'), t('plat.delete.title')))) return;
    await run(() => actions.requestDeletion(), () => { setDeleting(true); setInfo(t('plat.delete.requested')); });
  };

  const send = () => run(() => actions.sendFeedback(kind, message, screen), () => { setMessage(''); setInfo(t('plat.feedback.thanks')); });

  return (
    <View style={{ gap: spacing.lg }}>
      <Note text={t('plat.beta')} />
      {error ? <Note text={error} danger /> : null}
      {info ? <Note text={info} /> : null}

      <Heading text={t('plat.notif.settings')} />
      <Card>
        <ToggleSwitch label={t('plat.notif.orders')} value={prefs.orders} onValueChange={(v) => changePref('orders', v)} />
        <ToggleSwitch label={t('plat.notif.chat')} value={prefs.chat} onValueChange={(v) => changePref('chat', v)} />
        <ToggleSwitch label={t('plat.notif.alerts')} value={prefs.alerts} onValueChange={(v) => changePref('alerts', v)} />
        <ToggleSwitch label={t('plat.notif.promotions')} value={prefs.promotions} onValueChange={(v) => changePref('promotions', v)} />
        <Note text={t('plat.notif.note')} />
      </Card>

      <Heading text={t('plat.privacy')} />
      <Card>
        <ToggleSwitch label={t('plat.analytics')} value={analytics} onValueChange={(v) => { setAnalytics(v); void run(() => actions.setConsents(v)); }} />
        <Note text={t('plat.privacyNote')} />
        <Button label={t('plat.export')} variant="secondary" onPress={() => { void exportData(); }} disabled={busy} />
      </Card>

      <Heading text={t('plat.blocked')} />
      <Card>
        {blocked.length === 0 ? <Note text={t('plat.blocked.none')} /> : blocked.map((b, i) => (
          <View key={b.id} style={{ gap: spacing.sm }}>
            <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('plat.blocked.person', { n: i + 1 })}</Text>
            <Button label={t('plat.unblock')} variant="secondary" onPress={() => { void run(() => actions.unblock(b.id), () => setBlocked((cur) => cur.filter((x) => x.id !== b.id))); }} disabled={busy} />
          </View>
        ))}
      </Card>

      <Heading text={t('plat.help')} />
      <Card>
        {faqKeys.map((n) => (
          <View key={n} style={{ gap: spacing.xs }}>
            <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '600' }}>{t(`plat.faq.${n}.q` as 'plat.faq.1.q')}</Text>
            <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t(`plat.faq.${n}.a` as 'plat.faq.1.a')}</Text>
          </View>
        ))}
      </Card>

      <Heading text={t('plat.feedback.title')} />
      <Card>
        <ToggleSwitch label={t('plat.feedback.support')} value={kind === 'support'} onValueChange={(v) => setKind(v ? 'support' : 'feedback')} />
        <TextField label={t('plat.feedback.message')} value={message} onChangeText={setMessage} multiline maxLength={2000} />
        <Button label={busy ? t('common.sending') : t('plat.feedback.send')} onPress={() => { void send(); }} disabled={busy || message.trim() === ''} />
      </Card>

      <Heading text={t('plat.delete.title')} />
      <Card>
        {deleting ? (
          <>
            <Note text={t('plat.delete.requested')} />
            <Button label={t('plat.delete.cancel')} variant="secondary" onPress={() => { void run(() => actions.cancelDeletion(), () => setDeleting(false)); }} disabled={busy} />
          </>
        ) : <Button label={t('plat.delete.title')} variant="secondary" onPress={() => { void askDelete(); }} disabled={busy} />}
      </Card>
    </View>
  );
};

/** On an order: report the other person or block them. Reporting needs a reason; blocking asks first. */
export const ReportBlockCard = ({ onReport, onBlock }: {
  onReport: (reason: ReportReason) => Promise<{ ok: boolean; message?: string }>;
  onBlock: () => Promise<{ ok: boolean; message?: string }>;
}) => {
  const t = useT();
  const [open, setOpen] = useState(false);
  const [info, setInfo] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const report = async (reason: ReportReason) => {
    if (busy) return;
    setBusy(true); setError(null);
    const r = await onReport(reason);
    setBusy(false);
    if (r.ok) { setOpen(false); setInfo(t('plat.safety.reported')); } else setError(r.message ?? null);
  };
  const block = async () => {
    if (busy || !(await confirmAction(t('plat.safety.blockAsk'), t('plat.safety.blockBody'), t('plat.safety.block')))) return;
    setBusy(true); setError(null);
    const r = await onBlock();
    setBusy(false);
    if (r.ok) setInfo(t('plat.safety.blocked')); else setError(r.message ?? null);
  };

  return (
    <Card>
      <Heading text={t('plat.safety.title')} />
      {info ? <Note text={info} /> : null}
      {error ? <Note text={error} danger /> : null}
      {open ? (
        <View style={{ gap: spacing.sm }}>
          <Note text={t('plat.safety.why')} />
          {reportReasons.map((r) => <Button key={r} label={reportReasonLabel[r]} variant="secondary" onPress={() => { void report(r); }} disabled={busy} />)}
        </View>
      ) : <Button label={t('plat.safety.report')} variant="secondary" onPress={() => setOpen(true)} />}
      <Button label={t('plat.safety.block')} variant="secondary" onPress={() => { void block(); }} disabled={busy} />
    </Card>
  );
};
