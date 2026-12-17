'use client';
import { useEffect, useState } from 'react';
import { dayRangeProblem } from '@lelelolo/types';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, Muted, Notice, Row, Select, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Settings = { weight_stars: number; weight_completed: number; weight_cancel_penalty: number; new_vendor_bonus: number; new_vendor_days: number; completed_cap: number; max_pins: number; max_franchise_pins: number; weight_reply: number; half_life_days: number; badge_top_n: number; badge_min_reviews: number; max_sponsored: number };
type Preview = { vendor_id: string; shop_name: string; score: number; pinned: boolean; stars: number; review_count: number; top_rated: boolean };
type Board = { place: number; vendor_id: string; shop_name: string; stars: number; review_count: number };
type Sponsor = { vendor_id: string; shop_name: string; starts_at: string; ends_at: string | null; live: boolean; country_name: string | null };
type Entry = { id: string; created_at: string; action: string };

export default function Ranking() {
  const client = getClient();
  const settings = useLoad<Settings>(async () => (client ? client.from('ranking_settings').select('weight_stars, weight_completed, weight_cancel_penalty, new_vendor_bonus, new_vendor_days, completed_cap, max_pins, weight_reply, half_life_days, badge_top_n, badge_min_reviews, max_sponsored, max_franchise_pins').single() : { data: null, error: { message: 'not connected' } }));
  const preview = useLoad<Preview[]>(async () => (client ? client.rpc('ranking_preview') : { data: null, error: { message: 'not connected' } }));
  const countries = useLoad<{ id: string; name: string }[]>(async () => (client ? client.from('countries').select('id, name:name_en').order('name_en') : { data: null, error: { message: 'not connected' } }));
  const [sponsorCountry, setSponsorCountry] = useState('');
  const sponsored = useLoad<Sponsor[]>(async () => (client ? client.rpc('sponsored_list') : { data: null, error: { message: 'not connected' } }));
  const [sponsorVendor, setSponsorVendor] = useState('');
  const [sponsorStart, setSponsorStart] = useState('');
  const [sponsorEnd, setSponsorEnd] = useState('');
  const [maxSponsored, setMaxSponsored] = useState('');
  const [maxFranchisePins, setMaxFranchisePins] = useState('');
  const tuning = useLoad<Record<string, number>>(async () => (client ? client.from('ranking_settings').select('distance_points_per_km, prior_reviews, prior_stars, text_bonus, photo_bonus, repeat_weight, reply_min_reviews, cancel_min_orders, leaderboard_size').single() : { data: null, error: { message: 'not connected' } }));
  const [tune, setTune] = useState({ distance: '', priorReviews: '', priorStars: '', text: '', photo: '', repeat: '', replyMin: '', cancelMin: '', board: '' });
  const setT = (k: keyof typeof tune) => (x: string) => setTune((prev) => ({ ...prev, [k]: x.replace(/[^0-9.]/g, '') }));
  useEffect(() => {
    const t = tuning.data;
    if (t) setTune({ distance: String(t.distance_points_per_km), priorReviews: String(t.prior_reviews), priorStars: String(t.prior_stars), text: String(t.text_bonus), photo: String(t.photo_bonus), repeat: String(t.repeat_weight), replyMin: String(t.reply_min_reviews), cancelMin: String(t.cancel_min_orders), board: String(t.leaderboard_size) });
  }, [tuning.data]);
  const tuneReady = Object.values(tune).every((x) => x !== '' && Number.isFinite(Number(x)));
  const saveTuning = () => { if (client && tuneReady) void run(async () => client.rpc('set_ranking_tuning', { p_distance: Number(tune.distance), p_prior_reviews: Number(tune.priorReviews), p_prior_stars: Number(tune.priorStars), p_text: Number(tune.text), p_photo: Number(tune.photo), p_repeat: Number(tune.repeat), p_reply_min: Math.round(Number(tune.replyMin)), p_cancel_min: Math.round(Number(tune.cancelMin)), p_board: Math.round(Number(tune.board)) }), 'Fine tuning saved', async () => { await tuning.reload(); await refresh(); }); };
  const log = useLoad<Entry[]>(async () => (client ? client.from('ranking_log').select('id, created_at, action').order('created_at', { ascending: false }).limit(20) : { data: null, error: { message: 'not connected' } }));
  const [v, setV] = useState({ stars: '', completed: '', cancel: '', bonus: '', days: '', cap: '', pins: '', reply: '', half: '', topN: '', minReviews: '' });
  const [boardCategory, setBoardCategory] = useState('');
  const [boardFranchise, setBoardFranchise] = useState('');
  const categories = useLoad<{ id: string; name: string }[]>(async () => (client ? client.from('categories').select('id, name').order('name') : { data: null, error: { message: 'not connected' } }));
  const franchises = useLoad<{ id: string; name: string }[]>(async () => (client ? client.from('franchises').select('id, name').eq('is_master', false).order('name') : { data: null, error: { message: 'not connected' } }));
  const board = useLoad<Board[]>(async () => (client ? client.rpc('leaderboard', { p_category: boardCategory || null, p_franchise: boardFranchise || null, p_limit: null }) : { data: null, error: { message: 'not connected' } }), true, `${boardCategory}|${boardFranchise}`);
  const { busy, message, run } = useAction();
  useEffect(() => {
    const s = settings.data;
    if (s) { setMaxSponsored(String(s.max_sponsored)); setMaxFranchisePins(String(s.max_franchise_pins)); }
    if (s) setV({ stars: String(s.weight_stars), completed: String(s.weight_completed), cancel: String(s.weight_cancel_penalty), bonus: String(s.new_vendor_bonus), days: String(s.new_vendor_days), cap: String(s.completed_cap), pins: String(s.max_pins), reply: String(s.weight_reply), half: String(s.half_life_days), topN: String(s.badge_top_n), minReviews: String(s.badge_min_reviews) });
  }, [settings.data]);
  const set = (key: keyof typeof v) => (value: string) => setV({ ...v, [key]: value.replace(/[^0-9]/g, '') });
  const refresh = async () => { await Promise.all([settings.reload(), preview.reload(), log.reload(), board.reload(), sponsored.reload()]); };
  const save = () => {
    if (!client) return;
    const n = (x: string) => Number(x);
    void run(async () => client.rpc('set_ranking_settings', { p_stars: n(v.stars), p_completed: n(v.completed), p_cancel: n(v.cancel), p_bonus: n(v.bonus), p_bonus_days: n(v.days), p_cap: n(v.cap), p_max_pins: n(v.pins), p_reply: n(v.reply), p_half_life: n(v.half), p_top_n: n(v.topN), p_min_reviews: n(v.minReviews) }), 'Ranking saved', refresh);
  };
  const isDay = (x: string) => x === '' || /^\d{4}-\d{2}-\d{2}$/.test(x);
  const toIso = (x: string): string | null => (x === '' ? null : new Date(`${x}T00:00:00`).toISOString());
  const sponsor = () => {
    if (!client || sponsorVendor === '') return;
    if (!isDay(sponsorStart) || !isDay(sponsorEnd)) { return; }
    void run(async () => client.rpc('set_sponsored', { p_vendor: sponsorVendor, p_starts: toIso(sponsorStart), p_ends: toIso(sponsorEnd), p_country: sponsorCountry === '' ? null : sponsorCountry }), 'Vendor sponsored', async () => { setSponsorVendor(''); setSponsorCountry(''); setSponsorStart(''); setSponsorEnd(''); await refresh(); });
  };
  const unsponsor = (id: string) => { if (client) void run(async () => client.rpc('remove_sponsored', { p_vendor: id }), 'Sponsored removed', refresh); };
  const saveMaxFranchisePins = () => { if (client) void run(async () => client.rpc('set_max_franchise_pins', { p_max: Number(maxFranchisePins) }), 'Limit saved', refresh); };
  const saveMaxSponsored = () => { if (client) void run(async () => client.rpc('set_max_sponsored', { p_max: Number(maxSponsored) }), 'Limit saved', refresh); };
  const day = (iso: string | null) => (iso ? iso.slice(0, 10) : 'no end');
  const pin = (id: string, pinned: boolean) => { if (client) void run(async () => client.rpc('set_vendor_pin', { p_vendor: id, p_pinned: pinned }), pinned ? 'Vendor pinned' : 'Vendor unpinned', refresh); };

  return (
    <Shell area="master" title="Ranking">
      <Card title="Score weights">
        <Muted>Each vendor gets a score from 0 to 100: stars (smoothed, so one review cannot decide it), finished jobs up to the cap, minus a penalty for cancellations (counted once a vendor has 5 or more finished or cancelled jobs), plus a bonus while the vendor is new. The weights are the most points each part can add or remove. The Recommended sort in the app uses this score, with distance still counting.</Muted>
        {settings.error ? <Notice kind="error">{settings.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Row>
          <Field kind="integer" label="Stars (points)" value={v.stars} onChange={set('stars')} inputMode="numeric" maxLength={3} />
          <Field kind="integer" label="Finished jobs (points)" value={v.completed} onChange={set('completed')} inputMode="numeric" maxLength={3} />
          <Field kind="integer" label="Finished jobs for full points" value={v.cap} onChange={set('cap')} inputMode="numeric" maxLength={4} />
          <Field kind="integer" label="Cancellation penalty (points)" value={v.cancel} onChange={set('cancel')} inputMode="numeric" maxLength={3} />
        </Row>
        <Row>
          <Field kind="integer" label="New vendor bonus (points)" value={v.bonus} onChange={set('bonus')} inputMode="numeric" maxLength={3} />
          <Field kind="integer" label="New vendor for (days)" value={v.days} onChange={set('days')} inputMode="numeric" maxLength={3} />
          <Field kind="integer" label="Most pinned vendors" value={v.pins} onChange={set('pins')} inputMode="numeric" maxLength={2} />
        </Row>
        <Muted>Reviews: each review counts for less as it gets older (it halves every number of days below), and for more when it has text or photos. A customer's second and later review of the same vendor counts half. Vendors who reply to reviews (3 or more reviews) get up to the reply points. The Top rated badge goes to the best vendors in each category of each territory who have enough reviews.</Muted>
        <Row>
          <Field kind="integer" label="Reply to reviews (points)" value={v.reply} onChange={set('reply')} inputMode="numeric" maxLength={3} />
          <Field kind="integer" label="Review loses half its weight after (days)" value={v.half} onChange={set('half')} inputMode="numeric" maxLength={4} />
          <Field kind="integer" label="Top rated places per category" value={v.topN} onChange={set('topN')} inputMode="numeric" maxLength={2} />
          <Field kind="integer" label="Reviews needed for Top rated" value={v.minReviews} onChange={set('minReviews')} inputMode="numeric" maxLength={4} />
        </Row>
        <Row><Button label="Save ranking" onClick={save} disabled={busy || !client} /></Row>
      </Card>

      <Card title="Pinned vendors and preview">
        <Muted>Pinned vendors appear first on the front page, above boosted and scored vendors. Everyone else follows by score. The list below is the order before distance is counted.</Muted>
        {preview.error ? <Notice kind="error">{preview.error}</Notice> : null}
        <Table head={['Vendor', 'Score', 'Weighted stars', 'Reviews', 'Pinned', 'Top rated', '']} empty="No approved vendors yet." loading={preview.loading}
          rows={(preview.data ?? []).map((r) => [r.shop_name, String(r.score), r.review_count === 0 ? '—' : String(r.stars), String(r.review_count), r.pinned ? 'Pinned' : '—', r.top_rated ? 'Top rated' : '—', <Button key={r.vendor_id} label={r.pinned ? 'Unpin' : 'Pin'} variant="secondary" onClick={() => pin(r.vendor_id, !r.pinned)} disabled={busy} />])} />
      </Card>

      <Card title="Fine tuning">
        <Muted>The last numbers behind the ranking. Distance: points a vendor loses for each km from the customer (Recommended sort). Starting reviews and starting stars: the score begins as if every vendor already had this many reviews at this star level, so one review cannot decide it. Text and photo bonus: extra weight for a review with words or a picture. Repeat reviewer weight: how much a customer's second and later reviews of one vendor count (0 to 1). Minimums: reviews before the reply rate counts, and finished plus cancelled jobs before the cancellation penalty counts. Leaderboard size: places shown.</Muted>
        {tuning.error ? <Notice kind="error">{tuning.error}</Notice> : null}
        <Row>
          <Field label="Distance (points per km)" value={tune.distance} onChange={setT('distance')} inputMode="decimal" maxLength={5} />
          <Field label="Starting reviews" value={tune.priorReviews} onChange={setT('priorReviews')} inputMode="decimal" maxLength={4} />
          <Field label="Starting stars (1 to 5)" value={tune.priorStars} onChange={setT('priorStars')} inputMode="decimal" maxLength={3} />
        </Row>
        <Row>
          <Field label="Text bonus" value={tune.text} onChange={setT('text')} inputMode="decimal" maxLength={4} />
          <Field label="Photo bonus" value={tune.photo} onChange={setT('photo')} inputMode="decimal" maxLength={4} />
          <Field label="Repeat reviewer weight" value={tune.repeat} onChange={setT('repeat')} inputMode="decimal" maxLength={4} />
        </Row>
        <Row>
          <Field kind="integer" label="Reviews before reply rate counts" value={tune.replyMin} onChange={setT('replyMin')} inputMode="numeric" maxLength={3} />
          <Field kind="integer" label="Jobs before cancellations count" value={tune.cancelMin} onChange={setT('cancelMin')} inputMode="numeric" maxLength={3} />
          <Field kind="integer" label="Leaderboard size" value={tune.board} onChange={setT('board')} inputMode="numeric" maxLength={2} />
          <Button label="Save fine tuning" onClick={saveTuning} disabled={busy || !tuneReady} />
        </Row>
      </Card>
      <Card title="Franchise pins">
        <Muted>Each franchise can pin its own vendors (website: My franchise, Pinned vendors). A franchise pin shows first only to customers of that franchise's territory. Your Pinned vendors above work for everyone.</Muted>
        <Row>
          <Field kind="integer" label="Most pins per franchise" value={maxFranchisePins} onChange={(x) => setMaxFranchisePins(x.replace(/[^0-9]/g, ''))} inputMode="numeric" maxLength={2} />
          <Button label="Save limit" variant="secondary" onClick={saveMaxFranchisePins} disabled={busy || maxFranchisePins === ''} />
        </Row>
      </Card>
      <Card title="Sponsored vendors">
        <Muted>Vendors you choose appear in the Sponsored spots on the customer front page for the dates you set, always labelled "Sponsored". They rank just below Pinned vendors. This is set by hand; nothing is charged. Dates look like 2026-12-31; leave the first day empty to start now and the last day empty for no end.</Muted>
        {sponsored.error ? <Notice kind="error">{sponsored.error}</Notice> : null}
        <Table head={['Vendor', 'Country', 'From', 'Until', 'Live now', '']} empty="No sponsored vendors yet." loading={sponsored.loading}
          rows={(sponsored.data ?? []).map((s) => [s.shop_name, s.country_name ?? 'Everywhere', day(s.starts_at), day(s.ends_at), s.live ? 'Yes' : 'No', <Button key={s.vendor_id} label="Remove" variant="secondary" onClick={() => unsponsor(s.vendor_id)} disabled={busy} />])} />
        <Row>
          <Select label="Vendor" value={sponsorVendor} onChange={setSponsorVendor} options={[{ value: '', label: 'Choose a vendor' }, ...(preview.data ?? []).map((r) => ({ value: r.vendor_id, label: r.shop_name }))]} />
          <Select label="Country" value={sponsorCountry} onChange={setSponsorCountry} options={[{ value: '', label: 'Everywhere' }, ...(countries.data ?? []).map((c) => ({ value: c.id, label: c.name }))]} />
          <Field label="First day" type="date" value={sponsorStart} onChange={setSponsorStart} />
          <Field label="Last day" type="date" value={sponsorEnd} onChange={setSponsorEnd} />
          <Button label="Sponsor vendor" onClick={sponsor} disabled={busy || sponsorVendor === '' || !isDay(sponsorStart) || !isDay(sponsorEnd) || dayRangeProblem(sponsorStart, sponsorEnd) !== null} />
        </Row>
        {dayRangeProblem(sponsorStart, sponsorEnd) ? <Notice kind="error">{dayRangeProblem(sponsorStart, sponsorEnd)}</Notice> : null}
        <Row>
          <Field kind="integer" label="Most live at once" value={maxSponsored} onChange={(x) => setMaxSponsored(x.replace(/[^0-9]/g, ''))} inputMode="numeric" maxLength={2} />
          <Button label="Save limit" variant="secondary" onClick={saveMaxSponsored} disabled={busy || maxSponsored === ''} />
        </Row>
      </Card>

      <Card title="Leaderboard">
        <Muted>Vendors ranked by weighted stars, for one category and territory. Only vendors with enough reviews are listed.</Muted>
        <Row>
          <Select label="Category" value={boardCategory} onChange={setBoardCategory} options={[{ value: '', label: 'All categories' }, ...(categories.data ?? []).map((c) => ({ value: c.id, label: c.name }))]} />
          <Select label="Territory" value={boardFranchise} onChange={setBoardFranchise} options={[{ value: '', label: 'All territories' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
        </Row>
        {board.error ? <Notice kind="error">{board.error}</Notice> : null}
        <Table head={['Place', 'Vendor', 'Weighted stars', 'Reviews']} empty="No vendor has enough reviews yet." loading={board.loading} rows={(board.data ?? []).map((b) => [String(b.place), b.shop_name, String(b.stars), String(b.review_count)])} />
      </Card>

      <Card title="Recent changes">
        <Table head={['When', 'Change']} empty="No changes yet." loading={log.loading} rows={(log.data ?? []).map((e) => [new Date(e.created_at).toLocaleString(), e.action === 'settings' ? 'Weights or limits changed' : e.action === 'pin' ? 'Vendor pinned' : e.action === 'unpin' ? 'Vendor unpinned' : e.action === 'sponsor' ? 'Vendor sponsored' : 'Sponsored removed'])} />
      </Card>
    </Shell>
  );
}
