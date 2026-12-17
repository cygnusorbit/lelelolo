"""Notice sender (Master and Franchise) on the website, plus Delete on a notification in the customer app.
Followed: PromoEditor / admin and franchise promos pages (website), planned Notification centre."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("200_notices-web")
p.create("apps/web/src/components/NoticeSender.tsx", r"""'use client';
import { useState } from 'react';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Button, Card, Field, Muted, Notice, Row, Table } from './ui';

type Sent = { id: string; title_en: string; title_th: string; recipients: number; created_at: string };

/**
 * Notices: a message that lands in every customer's Messages, Latest updates (and as a phone notification when they allow promotions).
 * franchiseId null: every customer (Master only). A franchise id: only that franchise's customers.
 */
export const NoticeSender = ({ franchiseId, scopeLabel }: { franchiseId: string | null; scopeLabel: string }) => {
  const client = getClient();
  const sent = useLoad<Sent[]>(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const q = client.from('notices').select('id, title_en, title_th, recipients, created_at').order('created_at', { ascending: false }).limit(30);
    return franchiseId === null ? q.is('franchise_id', null) : q.eq('franchise_id', franchiseId);
  }, true, franchiseId);
  const [titleEn, setTitleEn] = useState('');
  const [titleTh, setTitleTh] = useState('');
  const [bodyEn, setBodyEn] = useState('');
  const [bodyTh, setBodyTh] = useState('');
  const [problem, setProblem] = useState<string | null>(null);
  const { busy, message, run } = useAction();

  const send = async () => {
    if (!client) return;
    setProblem(null);
    if (titleEn.trim() === '' || titleTh.trim() === '') { setProblem('Write the title in English and in Thai.'); return; }
    if (titleEn.length > 60 || titleTh.length > 60 || bodyEn.length > 300 || bodyTh.length > 300) { setProblem('Titles can be 60 characters and text 300.'); return; }
    if (!window.confirm(`Send this notice to ${scopeLabel} now? It cannot be taken back.`)) return;
    const ok = await run(() => client.rpc('send_notice', { p_franchise: franchiseId, p_title_en: titleEn.trim(), p_title_th: titleTh.trim(), p_body_en: bodyEn.trim(), p_body_th: bodyTh.trim() }), 'Notice sent.', sent.reload);
    if (ok) { setTitleEn(''); setTitleTh(''); setBodyEn(''); setBodyTh(''); }
  };

  return (
    <>
      <Card title={`Send a notice to ${scopeLabel}`}>
        <Muted>It appears in the customer app under Messages, Latest updates, and as a phone notification for people who allow promotions. Write it in both languages. At most 3 notices a day for each audience.</Muted>
        <Field label="Title (English)" value={titleEn} onChange={setTitleEn} maxLength={60} />
        <Field label="Title (Thai)" value={titleTh} onChange={setTitleTh} maxLength={60} />
        <Field label="Text (English, optional)" value={bodyEn} onChange={setBodyEn} maxLength={300} />
        <Field label="Text (Thai, optional)" value={bodyTh} onChange={setBodyTh} maxLength={300} />
        {problem ? <Notice kind="error">{problem}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Row><Button label={busy ? 'Sending…' : 'Send notice'} onClick={() => { void send(); }} disabled={busy} /></Row>
      </Card>
      <Card title="Sent notices">
        {sent.error ? <Notice kind="error">{sent.error}</Notice> : null}
        <Table
          head={['Sent', 'Title (English / Thai)', 'Customers reached']}
          loading={sent.loading}
          empty="Nothing sent yet."
          rows={(sent.data ?? []).map((n) => [n.created_at.slice(0, 16).replace('T', ' '), `${n.title_en} / ${n.title_th}`, String(n.recipients)])}
        />
      </Card>
    </>
  );
};
""")
p.create("apps/web/src/app/admin/notices/page.tsx", r"""'use client';
import { useState } from 'react';
import { NoticeSender } from '../../../components/NoticeSender';
import { Shell } from '../../../components/Shell';
import { Select } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useLoad } from '../../../lib/useLoad';

type Franchise = { id: string; name: string };

/** Master: send a notice to every customer, or to one franchise's customers. */
export default function AdminNotices() {
  const client = getClient();
  const franchises = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name').eq('is_master', false).order('name') : { data: null, error: { message: 'not connected' } }));
  const [scope, setScope] = useState('');
  const label = scope === '' ? 'every customer' : `${(franchises.data ?? []).find((f) => f.id === scope)?.name ?? ''} customers`;
  return (
    <Shell area="master" title="Notices">
      <Select label="Who gets it" value={scope} onChange={setScope} options={[{ value: '', label: 'Every customer' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
      <NoticeSender franchiseId={scope === '' ? null : scope} scopeLabel={label} />
    </Shell>
  );
}
""")
p.create("apps/web/src/app/franchise/notices/page.tsx", r"""'use client';
import { NoticeSender } from '../../../components/NoticeSender';
import { Shell } from '../../../components/Shell';
import { Notice } from '../../../components/ui';
import { useSession } from '../../../lib/useSession';

/** Franchise staff: send a notice to their own franchise's customers. The Master uses Notices in the Master menu. */
export default function FranchiseNotices() {
  const session = useSession();
  const profile = session.status === 'signed_in' ? session.profile : null;
  return (
    <Shell area="franchise" title="Notices">
      {profile?.role === 'master' ? <Notice kind="info">As the Master, use Notices in the Master menu: you can choose any franchise there.</Notice> : null}
      {profile?.role === 'franchise' && profile.franchise_id ? <NoticeSender franchiseId={profile.franchise_id} scopeLabel="your franchise's customers" /> : null}
    </Shell>
  );
}
""")
N = "apps/web/src/lib/nav.ts"
p.replace_once(N, "  { href: '/admin/promos', label: 'Promos', area: 'master', group: 'Look and feel' },\n", "  { href: '/admin/promos', label: 'Promos', area: 'master', group: 'Look and feel' },\n  { href: '/admin/notices', label: 'Notices', area: 'master', group: 'Look and feel' },\n", done_if="/admin/notices")
p.replace_once(N, "  { href: '/franchise/promos', label: 'Franchise promos', area: 'franchise', group: 'Look and brand' },\n", "  { href: '/franchise/promos', label: 'Franchise promos', area: 'franchise', group: 'Look and brand' },\n  { href: '/franchise/notices', label: 'Franchise notices', area: 'franchise', group: 'Look and brand' },\n", done_if="/franchise/notices")

# app: delete a notification
p.replace_once("packages/supabase/src/platform.ts", "    markRead: (ids?: readonly string[])", "    deleteNotification: (id: string): Promise<ApiResult<null>> => call('delete_my_notification', { p_id: id }),\n    markRead: (ids?: readonly string[])", done_if="deleteNotification")
p.replace_once("packages/supabase/src/hooks.ts", "    return { items, unread: items ? unreadCount(items) : 0, error, reload, markAllRead };", """    const remove = useCallback(async (id: string) => {
      if (!apis) return;
      const r = await apis.platform.deleteNotification(id);
      if (r.ok) setItems((cur) => (cur ? cur.filter((n) => n.id !== id) : cur)); else setError(r.message);
    }, [apis]);
    return { items, unread: items ? unreadCount(items) : 0, error, reload, markAllRead, remove };""", done_if="deleteNotification(id)")
U = "packages/ui/src/PlatformViews.tsx"
p.replace_once(U, "export const NotificationList = ({ items, onOpen, onMarkAll }: { items: readonly NotificationView[] | null; onOpen: (n: NotificationView) => void; onMarkAll: () => void }) => {", "export const NotificationList = ({ items, onOpen, onMarkAll, onDelete }: { items: readonly NotificationView[] | null; onOpen: (n: NotificationView) => void; onMarkAll: () => void; onDelete?: (n: NotificationView) => void }) => {", done_if="onMarkAll, onDelete }")
p.replace_once(U, "          {n.orderId || n.conversationId ? <Button label={t('common.open')} variant=\"secondary\" onPress={() => onOpen(n)} /> : null}\n", "          {n.orderId || n.conversationId ? <Button label={t('common.open')} variant=\"secondary\" onPress={() => onOpen(n)} /> : null}\n          {onDelete ? <Button label={t('plat.notif.delete')} variant=\"secondary\" onPress={() => onDelete(n)} /> : null}\n", done_if="plat.notif.delete")
p.replace_once("apps/customer/app/notifications.tsx", "const { items, error, markAllRead } = useNotifications();", "const { items, error, markAllRead, remove } = useNotifications();", done_if="markAllRead, remove }")
p.replace_once("apps/customer/app/notifications.tsx", "        onMarkAll={() => { void markAllRead(); }}\n", "        onMarkAll={() => { void markAllRead(); }}\n        onDelete={(n) => { void remove(n.id); }}\n", done_if="onDelete={(n)")
p.replace_once("packages/i18n/src/messages/en.ts", "  'plat.notif.markAll': 'Mark all as read',\n", "  'plat.notif.markAll': 'Mark all as read',\n  'plat.notif.delete': 'Delete',\n", done_if="plat.notif.delete")
p.replace_once("packages/i18n/src/messages/th.ts", "  'plat.notif.markAll': ", "  'plat.notif.delete': 'ลบ',\n  'plat.notif.markAll': ", done_if="plat.notif.delete")
p.apply()
