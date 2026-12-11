"use client";
import { useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';
import { useSession } from '../../../lib/useSession';

type Report = { id: string; target_type: string; reason: string; note: string | null; created_at: string };
type Feedback = { id: string; kind: string; message: string; screen: string | null; app: string | null; created_at: string };
type Dispute = { id: string; order_id: string; reason: string; created_at: string };
type Flag = { id: string; user_id: string; reason: string; detail: string | null; created_at: string };
type Deletion = { user_id: string; requested_at: string };

const when = (iso: string): string => new Date(iso).toLocaleString();
const FLAG_REASON: Record<string, string> = { daily_limit: 'Too many rewards in a day', repeat_invites: 'Many invites in a day', manual: 'Reversed by an admin' };
const none = { data: null, error: { message: 'not connected' } } as const;

/** One place for everything people reported: content reports, feedback and support, disputes, reward flags and (Master) deletion requests. */
export default function Moderation() {
  const client = getClient();
  const session = useSession();
  const isMaster = session.status === 'signed_in' && session.profile?.role === 'master';
  const [note, setNote] = useState('');
  const { busy, message, run } = useAction();
  const reports = useLoad<Report[]>(async () => (client ? client.from('content_reports').select('id, target_type, reason, note, created_at').eq('status', 'open').order('created_at').limit(50) : none));
  const feedback = useLoad<Feedback[]>(async () => (client ? client.from('feedback_messages').select('id, kind, message, screen, app, created_at').eq('status', 'open').order('created_at').limit(50) : none));
  const disputes = useLoad<Dispute[]>(async () => (client ? client.from('order_disputes').select('id, order_id, reason, created_at').eq('status', 'open').order('created_at').limit(50) : none));
  const flags = useLoad<Flag[]>(async () => (client ? client.from('reward_flags').select('id, user_id, reason, detail, created_at').is('resolved_at', null).order('created_at').limit(50) : none));
  const deletions = useLoad<Deletion[]>(async () => (client ? client.from('deletion_requests').select('user_id, requested_at').eq('status', 'requested').order('requested_at').limit(50) : none), isMaster);

  const rpc = (fn: string, args: Record<string, unknown>, okText: string, after: () => Promise<void>) =>
    run(async () => (client ? client.rpc(fn, args) : { error: { message: 'not connected' } }), okText, after);

  return (
    <Shell area="franchise" title="Moderation">
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}

      <Card>
        <H2>Reported content</H2>
        <Muted>Reports about people, services and messages. "Act" means you took action; "Dismiss" means nothing was wrong.</Muted>
        {reports.error ? <Notice kind="error">{reports.error}</Notice> : null}
        <Table head={['What', 'Why', 'Note', 'Reported', '']} empty="Nothing to review." loading={reports.loading}
          rows={(reports.data ?? []).map((r) => [r.target_type, r.reason, r.note ?? '', when(r.created_at),
            <Row key={r.id}>
              <Button label="Act" disabled={busy} onClick={() => { void rpc('resolve_content_report', { p_report: r.id, p_action: 'actioned' }, 'Marked as acted on', reports.reload); }} />
              <Button label="Dismiss" variant="secondary" disabled={busy} onClick={() => { void rpc('resolve_content_report', { p_report: r.id, p_action: 'dismissed' }, 'Dismissed', reports.reload); }} />
            </Row>])} />
      </Card>

      <Card>
        <H2>Feedback and support</H2>
        {feedback.error ? <Notice kind="error">{feedback.error}</Notice> : null}
        <Table head={['Type', 'Message', 'Where', 'Sent', '']} empty="Inbox is empty." loading={feedback.loading}
          rows={(feedback.data ?? []).map((f) => [f.kind, f.message, [f.app, f.screen].filter(Boolean).join(' / '), when(f.created_at),
            <Button key={f.id} label="Close" variant="secondary" disabled={busy} onClick={() => { void rpc('close_feedback', { p_id: f.id }, 'Closed', feedback.reload); }} />])} />
      </Card>

      <Card>
        <H2>Order disputes</H2>
        <Muted>While a dispute is open the rewards for that order stay on hold. Decide whether the rewards stand or are taken back.</Muted>
        <Field label="Note for the record (optional)" value={note} onChange={setNote} maxLength={500} />
        {disputes.error ? <Notice kind="error">{disputes.error}</Notice> : null}
        <Table head={['Order', 'What happened', 'Opened', '']} empty="No open disputes." loading={disputes.loading}
          rows={(disputes.data ?? []).map((d) => [d.order_id.slice(0, 8), d.reason, when(d.created_at),
            <Row key={d.id}>
              <Button label="Rewards stand" disabled={busy} onClick={() => { void rpc('resolve_dispute', { p_dispute: d.id, p_note: note.trim() === '' ? null : note.trim(), p_reverse_rewards: false }, 'Dispute closed', disputes.reload); }} />
              <Button label="Take rewards back" variant="secondary" disabled={busy} onClick={() => { void rpc('resolve_dispute', { p_dispute: d.id, p_note: note.trim() === '' ? null : note.trim(), p_reverse_rewards: true }, 'Dispute closed, rewards taken back', disputes.reload); }} />
            </Row>])} />
      </Card>

      <Card>
        <H2>Reward flags</H2>
        <Muted>Raised automatically when someone hits the daily reward limit or sends many invites.</Muted>
        {flags.error ? <Notice kind="error">{flags.error}</Notice> : null}
        <Table head={['Person', 'Why', 'Detail', 'When', '']} empty="No flags." loading={flags.loading}
          rows={(flags.data ?? []).map((f) => [f.user_id.slice(0, 8), FLAG_REASON[f.reason] ?? f.reason, f.detail ?? '', when(f.created_at),
            <Button key={f.id} label="Mark as checked" variant="secondary" disabled={busy} onClick={() => { void rpc('resolve_reward_flag', { p_flag: f.id }, 'Flag cleared', flags.reload); }} />])} />
      </Card>

      {isMaster ? (
        <Card>
          <H2>Account deletion requests</H2>
          <Muted>The shop is already hidden. Remove the sign-in account in the Supabase dashboard, then mark the request as done here.</Muted>
          {deletions.error ? <Notice kind="error">{deletions.error}</Notice> : null}
          <Table head={['Person', 'Asked', '']} empty="No requests." loading={deletions.loading}
            rows={(deletions.data ?? []).map((d) => [d.user_id.slice(0, 8), when(d.requested_at),
              <Row key={d.user_id}>
                <Button label="Mark as done" disabled={busy} onClick={() => { void rpc('handle_deletion_request', { p_user: d.user_id, p_status: 'done' }, 'Marked as done', deletions.reload); }} />
                <Button label="Decline" variant="secondary" disabled={busy} onClick={() => { void rpc('handle_deletion_request', { p_user: d.user_id, p_status: 'cancelled' }, 'Declined', deletions.reload); }} />
              </Row>])} />
        </Card>
      ) : null}
    </Shell>
  );
}
