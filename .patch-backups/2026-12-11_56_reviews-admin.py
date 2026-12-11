"""Phase 8e (part 1): admin Reviews page. Open reports (hide or keep), hidden reviews (restore), and for the master the list of review topics.
Follows: apps/web/src/app/admin/categories/page.tsx (useLoad, useAction, Table, Switch, Field), Shell NAV, the database functions of 0012_reviews.sql.
The website is English-only, so no catalog keys. Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_56_reviews-admin.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("2026-12-11_56_reviews-admin")

PAGE = r''''use client';
import { useState } from 'react';
import { reviewReasonLabel, reviewTagLabel, type ReviewReason } from '@lelelolo/types';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row, Switch, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';
import { useSession } from '../../../lib/useSession';

type ReviewBits = { id: string; rating: number; body: string | null; tags: string[]; status: string };
type Report = { id: string; reason: ReviewReason; note: string | null; created_at: string; reviews: ReviewBits | null };
type Hidden = ReviewBits & { created_at: string };
type TagCode = { code: string; active: boolean };

const TAG_CODE = /^[a-z][a-z0-9_]{1,30}$/;
const when = (iso: string): string => new Date(iso).toLocaleString();
const stars = (n: number): string => '★'.repeat(n) + '☆'.repeat(5 - n);
const shorten = (text: string | null): string => (text === null || text === '' ? '(no text)' : text.length > 160 ? `${text.slice(0, 160)}…` : text);

/** Moderation of customer reviews. Staff see their own franchise only (the database enforces it); the master also manages the topic list. */
export default function ReviewsAdmin() {
  const client = getClient();
  const session = useSession();
  const isMaster = session.status === 'signed_in' && session.profile?.role === 'master';
  const none = { data: null, error: { message: 'not connected' } };
  const reports = useLoad<Report[]>(async () => (client ? client.from('review_reports').select('id, reason, note, created_at, reviews(id, rating, body, tags, status)').eq('status', 'open').order('created_at').returns<Report[]>() : none));
  const hidden = useLoad<Hidden[]>(async () => (client ? client.from('reviews').select('id, rating, body, tags, status, created_at').eq('status', 'hidden').order('created_at', { ascending: false }).limit(50) : none));
  const tagList = useLoad<TagCode[]>(async () => (client ? client.from('review_tag_codes').select('code, active').order('code') : none), isMaster);
  const [code, setCode] = useState('');
  const [codeProblem, setCodeProblem] = useState<string | null>(null);
  const { busy, message, run } = useAction();

  const refresh = async () => { await Promise.all([reports.reload(), hidden.reload(), isMaster ? tagList.reload() : Promise.resolve()]); };
  const resolve = (id: string, action: 'hide' | 'dismiss') =>
    run(async () => (client ? client.rpc('resolve_review_report', { p_report: id, p_action: action }) : { error: { message: 'not connected' } }), action === 'hide' ? 'Review hidden' : 'Report dismissed', refresh);
  const restore = (id: string) =>
    run(async () => (client ? client.rpc('set_review_status', { p_review: id, p_status: 'published' }) : { error: { message: 'not connected' } }), 'Review is public again', refresh);
  const setActive = (c: string, active: boolean) =>
    run(async () => (client ? client.from('review_tag_codes').update({ active }).eq('code', c) : { error: { message: 'not connected' } }), 'Saved', refresh);
  const addTag = async () => {
    const next = code.trim().toLowerCase();
    if (!TAG_CODE.test(next)) { setCodeProblem('Use 2 to 31 lowercase letters, digits or underscores, starting with a letter (for example free_parking).'); return; }
    setCodeProblem(null);
    const ok = await run(async () => (client ? client.from('review_tag_codes').insert({ code: next }) : { error: { message: 'not connected' } }), 'Topic added. Add its Thai and English label to the apps before customers see it nicely.', refresh);
    if (ok) setCode('');
  };

  return (
    <Shell area="franchise" title="Reviews">
      <Card>
        <H2>Reported reviews</H2>
        <Muted>Hide a review that breaks the rules; it disappears from the shop page and the shop's numbers. Keep it if the report is wrong.</Muted>
        {reports.error ? <Notice kind="error">{reports.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table
          head={['Reason', 'Stars', 'Review', 'Reported', '']}
          empty="No open reports."
          loading={reports.loading}
          rows={(reports.data ?? []).map((r) => [
            <span key={`a${r.id}`}>{reviewReasonLabel[r.reason]}{r.note ? <><br /><small>{r.note}</small></> : null}</span>,
            r.reviews ? stars(r.reviews.rating) : '–',
            r.reviews ? <span key={`b${r.id}`}>{shorten(r.reviews.body)}{r.reviews.tags.length > 0 ? <><br /><small>{r.reviews.tags.map(reviewTagLabel).join(" · ")}</small></> : null}</span> : '(deleted)',
            when(r.created_at),
            <Row key={`c${r.id}`}>
              <Button label="Hide review" disabled={busy} onClick={() => { void resolve(r.id, 'hide'); }} />
              <Button label="Keep" variant="secondary" disabled={busy} onClick={() => { void resolve(r.id, 'dismiss'); }} />
            </Row>,
          ])}
        />
      </Card>

      <Card>
        <H2>Hidden reviews</H2>
        <Muted>The latest 50. Restoring a review puts it back on the shop page.</Muted>
        {hidden.error ? <Notice kind="error">{hidden.error}</Notice> : null}
        <Table
          head={['Stars', 'Review', 'Written', '']}
          empty="No hidden reviews."
          loading={hidden.loading}
          rows={(hidden.data ?? []).map((r) => [stars(r.rating), shorten(r.body), when(r.created_at), <Button key={r.id} label="Restore" variant="secondary" disabled={busy} onClick={() => { void restore(r.id); }} />])}
        />
      </Card>

      {isMaster ? (
        <Card>
          <H2>Review topics</H2>
          <Muted>The topics customers can tick. Switching one off hides it from new reviews; old reviews keep it.</Muted>
          {tagList.error ? <Notice kind="error">{tagList.error}</Notice> : null}
          <Table
            head={['Topic', 'Code', 'Offered']}
            empty="No topics."
            loading={tagList.loading}
            rows={(tagList.data ?? []).map((t) => [reviewTagLabel(t.code), t.code, <Switch key={t.code} label={t.active ? 'On' : 'Off'} value={t.active} disabled={busy} onChange={(v) => { void setActive(t.code, v); }} />])}
          />
          <Row>
            <Field label="New topic code" value={code} onChange={setCode} placeholder="free_parking" maxLength={31} />
            <Button label="Add topic" onClick={() => { void addTag(); }} disabled={busy || code.trim() === ''} />
          </Row>
          {codeProblem ? <Notice kind="error">{codeProblem}</Notice> : null}
        </Card>
      ) : null}
    </Shell>
  );
}
'''
p.create("apps/web/src/app/franchise/reviews/page.tsx", PAGE)
p.replace_once("apps/web/src/components/Shell.tsx", "  { href: '/franchise', label: 'My franchise', area: 'franchise' },\n", "  { href: '/franchise', label: 'My franchise', area: 'franchise' },\n  { href: '/franchise/reviews', label: 'Reviews', area: 'franchise' },\n")
p.apply()
print("\n".join(p.notes))
