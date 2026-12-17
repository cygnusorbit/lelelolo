"""Patch 238: the last fixed ranking numbers become Master settings (migration 0071)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("238_ranking_tuning")
p.replace_once("packages/db-tests/src/harness.ts", "  await db.exec(migration('0070_franchise_pins.sql'));", "  await db.exec(migration('0070_franchise_pins.sql'));\n  await db.exec(migration('0071_ranking_tuning.sql'));")
p.create("packages/db-tests/src/rankingTuning.test.ts", """import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });
const tune = (distance: string, board = 10) => `select public.set_ranking_tuning(${distance}, 3, 4, 0.25, 0.25, 0.5, 3, 5, ${board})`;

describe('ranking fine tuning', () => {
  it('starts with the old fixed numbers', async () => {
    const s = (await as<Record<string, string>>(db, ID.master, 'select distance_points_per_km, prior_reviews, prior_stars, text_bonus, photo_bonus, repeat_weight, reply_min_reviews, cancel_min_orders, leaderboard_size from ranking_settings'))[0]!;
    expect(Object.values(s).map(Number)).toEqual([2, 3, 4, 0.25, 0.25, 0.5, 3, 5, 10]);
  });
  it('only the master changes them, the apps get the distance weight, and it is logged', async () => {
    expect(await errorOf(db, ID.staffA, tune('4'))).toContain('only the master');
    expect(await errorOf(db, ID.master, tune('4'))).toBeNull();
    const rows = (await as<{ r: { distance_points: number }[] }>(db, ID.custA, 'select public.search_ranks() as r'))[0]!.r;
    expect(rows.length).toBeGreaterThan(0);
    expect(rows.every((x) => Number(x.distance_points) === 4)).toBe(true);
    expect(await errorOf(db, ID.master, tune('99'))).not.toBeNull(); // out of range is refused
    expect((await as<{ action: string }>(db, ID.master, `select action from ranking_log`)).map((l) => l.action)).toContain('settings');
  });
  it('a smaller smoothing lets a few reviews count for more', async () => {
    const stars = async () => Number((await as<{ stars: string }>(db, ID.master, `select stars from public.ranking_preview() where vendor_id = '${ID.vendorA}'`))[0]!.stars);
    const before = await stars();
    expect(before).toBeCloseTo(4, 1); // no reviews yet: the starting 4.0
    expect(await errorOf(db, ID.master, `select public.set_ranking_tuning(2, 3, 2, 0.25, 0.25, 0.5, 3, 5, 10)`)).toBeNull();
    expect(await stars()).toBeCloseTo(2, 1);
  });
});
""")
D = "packages/discovery/src"
p.replace_once(D + "/rows.ts", "sponsored: z.boolean().optional() });", "sponsored: z.boolean().optional(), distance_points: z.coerce.number().optional() });")
p.replace_once(D + "/rows.ts", "sponsored: rank.get(v.id)?.sponsored === true,", "sponsored: rank.get(v.id)?.sponsored === true, distancePoints: rank.get(v.id)?.distance_points,")
p.replace_once(D + "/search.ts", "  rankScore?: number;\n", "  rankScore?: number;\n  /** Points taken off the score for each km of distance (the Master's setting, migration 0071). Missing means the built-in default. */\n  distancePoints?: number;\n")
p.replace_once(D + "/search.ts", "(v.distanceM / 1000) * DISTANCE_POINTS_PER_KM;", "(v.distanceM / 1000) * (v.distancePoints ?? DISTANCE_POINTS_PER_KM);")
p.replace_once("packages/supabase/src/rewards.ts", "async leaderboard(categoryId: string | null, franchiseId: string | null, limit = 10)", "async leaderboard(categoryId: string | null, franchiseId: string | null, limit: number | null = null)")
p.replace_once("packages/supabase/src/rewards.ts", "/** The Leaderboard: best-rated vendors, optionally for one category and/or one territory (franchise). */", "/** The Leaderboard: best-rated vendors, optionally for one category and/or one territory (franchise). No limit means the Master's leaderboard size. */")
R = "apps/web/src/app/admin/ranking/page.tsx"
p.replace_once(R, "p_franchise: boardFranchise || null, p_limit: 10 }", "p_franchise: boardFranchise || null, p_limit: null }")
p.replace_once(R, "  const [maxFranchisePins, setMaxFranchisePins] = useState('');", """  const [maxFranchisePins, setMaxFranchisePins] = useState('');
  const tuning = useLoad<Record<string, number>>(async () => (client ? client.from('ranking_settings').select('distance_points_per_km, prior_reviews, prior_stars, text_bonus, photo_bonus, repeat_weight, reply_min_reviews, cancel_min_orders, leaderboard_size').single() : { data: null, error: { message: 'not connected' } }));
  const [tune, setTune] = useState({ distance: '', priorReviews: '', priorStars: '', text: '', photo: '', repeat: '', replyMin: '', cancelMin: '', board: '' });
  const setT = (k: keyof typeof tune) => (x: string) => setTune((prev) => ({ ...prev, [k]: x.replace(/[^0-9.]/g, '') }));
  useEffect(() => {
    const t = tuning.data;
    if (t) setTune({ distance: String(t.distance_points_per_km), priorReviews: String(t.prior_reviews), priorStars: String(t.prior_stars), text: String(t.text_bonus), photo: String(t.photo_bonus), repeat: String(t.repeat_weight), replyMin: String(t.reply_min_reviews), cancelMin: String(t.cancel_min_orders), board: String(t.leaderboard_size) });
  }, [tuning.data]);
  const tuneReady = Object.values(tune).every((x) => x !== '' && Number.isFinite(Number(x)));
  const saveTuning = () => { if (client && tuneReady) void run(async () => client.rpc('set_ranking_tuning', { p_distance: Number(tune.distance), p_prior_reviews: Number(tune.priorReviews), p_prior_stars: Number(tune.priorStars), p_text: Number(tune.text), p_photo: Number(tune.photo), p_repeat: Number(tune.repeat), p_reply_min: Math.round(Number(tune.replyMin)), p_cancel_min: Math.round(Number(tune.cancelMin)), p_board: Math.round(Number(tune.board)) }), 'Fine tuning saved', async () => { await tuning.reload(); await refresh(); }); };""")
p.replace_once(R, "      <Card title=\"Franchise pins\">", """      <Card title="Fine tuning">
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
          <Field label="Reviews before reply rate counts" value={tune.replyMin} onChange={setT('replyMin')} inputMode="numeric" maxLength={3} />
          <Field label="Jobs before cancellations count" value={tune.cancelMin} onChange={setT('cancelMin')} inputMode="numeric" maxLength={3} />
          <Field label="Leaderboard size" value={tune.board} onChange={setT('board')} inputMode="numeric" maxLength={2} />
          <Button label="Save fine tuning" onClick={saveTuning} disabled={busy || !tuneReady} />
        </Row>
      </Card>
      <Card title="Franchise pins">""")
p.replace_once("docs/MASTER_PLAN.md", "Website, Admin, Ranking: the Master sets the score weights,", "Website, Admin, Ranking: the Master sets the score weights and the fine tuning (distance points per km, review smoothing, text, photo and repeat-reviewer weights, minimums, Leaderboard size),")
p.replace_once("docs/STATUS.md", "- Franchise pins (patch 237,", "- Ranking fine tuning (patch 238, migration 0071; apply to TEST pending): the last fixed numbers (distance points per km, review smoothing, text and photo bonus, repeat reviewer weight, reply and cancellation minimums, Leaderboard size) are Master settings on Admin, Ranking, Fine tuning. Defaults equal the old fixed values. Not verified in a browser or on a phone.\n- Franchise pins (patch 237,")
p.replace_once("docs/TEST_CHECKLIST.md", "86. [ ] Website, My franchise, Pinned vendors", "87. [ ] Website, Admin, Ranking, Fine tuning: the nine boxes show 2, 3, 4, 0.25, 0.25, 0.5, 3, 5, 10. Change Distance to 10 and Save: in the customer app, Recommended favours nearby vendors much more. Change Leaderboard size to 3: the customer Leaderboard shows 3 places. A value out of range shows an error.\n86. [ ] Website, My franchise, Pinned vendors")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Ranking fine tuning (migration 0071): distance weight, review smoothing, bonuses, minimums and Leaderboard size are Master settings\n")
p.apply()
