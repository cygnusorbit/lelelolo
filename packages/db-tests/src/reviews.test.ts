import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

const STAFF_B = '00000000-0000-0000-0000-0000000000b2';
let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const finish = async (id: string) => {
  await su(`update orders set status = 'accepted' where id = '${id}'`);
  await su(`update orders set status = 'started' where id = '${id}'`);
  await su(`alter table orders disable trigger orders_proof_guard`);
  await su(`update orders set proof_photo_count = 1 where id = '${id}'`);
  await su(`alter table orders enable trigger orders_proof_guard`);
  await su(`update orders set status = 'done' where id = '${id}'`);
};
/** The first row of a query that must return one; fails the test with a clear message when it returns none. */
const firstRow = <T>(rows: readonly T[], what: string): T => {
  const row = rows[0];
  if (row === undefined) throw new Error(`${what} returned no row`);
  return row;
};
/** A finished order between a customer and vendor A. */
const doneOrder = async (customer: string): Promise<string> => {
  const row = firstRow((await db.query<{ id: string }>(`insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor) values ('${ID.fA}','${customer}','${ID.vendorA}',10000) returning id`)).rows, 'insert into orders');
  await finish(row.id);
  return row.id;
};
const arr = (xs: string[]) => `array[${xs.map((x) => `'${x}'`).join(',')}]::text[]`;
const submitSql = (order: string, rating: number, body: string | null = 'Good job', tags: string[] = [], photos: string[] = []) =>
  `select public.submit_review('${order}', ${rating}, ${body === null ? 'null' : `'${body}'`}, ${arr(tags)}, ${arr(photos)}) as id`;
const submit = async (who: string, order: string, rating: number, body: string | null = 'Good job', tags: string[] = [], photos: string[] = []): Promise<string> =>
  firstRow(await as<{ id: string }>(db, who, submitSql(order, rating, body, tags, photos)), 'submit_review').id;
const listSql = (args = '') => `select rating, reviewer_name, helpful_count, voted_by_me, vendor_reply from public.vendor_reviews('${ID.vendorA}'${args})`;

beforeEach(async () => { db = await makeDb(); });

describe('submitting a review', () => {
  it('only the customer of a finished order can review it, once', async () => {
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5))).toMatch(/after it is done/);
    await finish(ID.orderA);
    expect(await errorOf(db, ID.custA2, submitSql(ID.orderA, 5))).toMatch(/order not found/);
    expect(await errorOf(db, ID.vendorA, submitSql(ID.orderA, 5))).toMatch(/order not found/);
    expect(await errorOf(db, 'anon', submitSql(ID.orderA, 5))).not.toBeNull();
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5))).toBeNull();
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 4))).toMatch(/already has a review/);
    expect(await as(db, ID.custA, 'select rating from reviews')).toEqual([{ rating: 5 }]);
  });
  it('checks the rating, text, tags and photos', async () => {
    await finish(ID.orderA);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 0))).toMatch(/rating must be 1 to 5/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 6))).toMatch(/rating must be 1 to 5/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'x'.repeat(2001)))).toMatch(/too long/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'ok', ['nonsense']))).toMatch(/unknown tag/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'ok', ['on_time', 'on_time']))).toMatch(/must not repeat/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'ok', ['on_time', 'polite', 'clean_work', 'fair_price', 'good_communication', 'went_above']))).toMatch(/at most 5 tags/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'ok', [], ['someone-else/p.jpg']))).toMatch(/own folder/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'ok', [], [1, 2, 3, 4, 5].map((n) => `${ID.custA}/p${n}.jpg`)))).toMatch(/at most 4 photos/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, null, ['on_time'], [`${ID.custA}/p1.jpg`]))).toBeNull(); // stars alone, text is optional
  });
  it('the Master can add a tag and then customers can use it; a vendor cannot', async () => {
    await finish(ID.orderA);
    expect(await errorOf(db, ID.vendorA, `insert into review_tag_codes (code) values ('friendly')`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `insert into review_tag_codes (code) values ('friendly')`)).toBeNull();
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'ok', ['friendly']))).toBeNull();
  });
});

describe('rating numbers on the review profile', () => {
  it('count stars and tags, and drop a hidden review', async () => {
    await finish(ID.orderA);
    const o2 = await doneOrder(ID.custA2);
    const o3 = await doneOrder(ID.custA);
    const first = await submit(ID.custA, ID.orderA, 5, 'Great', ['on_time', 'polite']);
    await submit(ID.custA2, o2, 3, 'Fine', ['on_time']);
    await submit(ID.custA, o3, 1, null);
    const stats = `select review_count, rating_average::float8 as avg, star_counts, tag_counts from vendor_rating_stats where vendor_id = '${ID.vendorA}'`;
    expect(await as(db, 'anon', stats)).toEqual([{ review_count: 3, avg: 3, star_counts: [1, 0, 1, 0, 1], tag_counts: { on_time: 2, polite: 1 } }]);
    await as(db, ID.master, `select public.set_review_status('${first}', 'hidden')`);
    expect(await as(db, 'anon', stats)).toEqual([{ review_count: 2, avg: 2, star_counts: [1, 0, 1, 0, 0], tag_counts: { on_time: 1 } }]);
    await as(db, ID.master, `select public.set_review_status('${first}', 'published')`);
    expect((await as<{ review_count: number }>(db, 'anon', stats))[0]?.review_count).toBe(3);
  });
  it('nobody writes the numbers or the reviews directly', async () => {
    await finish(ID.orderA);
    const id = await submit(ID.custA, ID.orderA, 4);
    expect(await errorOf(db, ID.vendorA, `update vendor_rating_stats set review_count = 999 where vendor_id = '${ID.vendorA}'`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `update reviews set rating = 5 where id = '${id}'`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `update reviews set status = 'hidden' where id = '${id}'`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `delete from reviews where id = '${id}'`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `insert into reviews (franchise_id, order_id, vendor_id, customer_id, rating) values ('${ID.fA}','${ID.orderA}','${ID.vendorA}','${ID.custA}',5)`)).not.toBeNull();
    expect(await errorOf(db, ID.custA2, `insert into review_votes (review_id, user_id) values ('${id}','${ID.custA2}')`)).not.toBeNull();
    expect(await errorOf(db, 'anon', 'select count(*) from reviews')).not.toBeNull();
  });
});

describe('the public review list', () => {
  const three = async () => {
    await finish(ID.orderA);
    const o2 = await doneOrder(ID.custA2);
    const o3 = await doneOrder(ID.custA);
    await submit(ID.custA, ID.orderA, 5, 'Great', ['on_time', 'polite'], [`${ID.custA}/p1.jpg`]);
    await submit(ID.custA2, o2, 3, 'Fine', ['on_time']);
    await submit(ID.custA, o3, 1, null);
  };
  it('anyone can read it, with first names only, sorted and filtered', async () => {
    await three();
    const ratings = async (args: string) => (await as<{ rating: number }>(db, 'anon', `select rating from public.vendor_reviews('${ID.vendorA}'${args})`)).map((r) => r.rating);
    expect(await ratings(`, 'highest'`)).toEqual([5, 3, 1]);
    expect(await ratings(`, 'lowest'`)).toEqual([1, 3, 5]);
    expect(await ratings(`, 'relevant', 3`)).toEqual([3]);
    expect(await ratings(`, 'relevant', null, true`)).toEqual([5]);
    expect(await ratings(`, 'relevant', null, false, 'polite'`)).toEqual([5]);
    expect(await ratings(`, 'newest', null, false, null, 2, 0`)).toHaveLength(2);
    const rows = await as<{ reviewer_name: string; reviewer_review_count: number }>(db, 'anon', `select reviewer_name, reviewer_review_count from public.vendor_reviews('${ID.vendorA}', 'highest')`);
    expect(rows[0]).toEqual({ reviewer_name: 'Cust', reviewer_review_count: 2 });
    expect(JSON.stringify(rows)).not.toContain('+664');
    expect(await errorOf(db, 'anon', `select * from public.vendor_reviews('${ID.vendorA}', 'cheapest')`)).toMatch(/unknown sort/);
  });
  it('hides reviews that are hidden and shops that are not approved', async () => {
    await three();
    const [first] = await as<{ id: string }>(db, ID.custA, `select id from reviews where order_id = '${ID.orderA}'`);
    await as(db, ID.staffA, `select public.set_review_status('${first!.id}', 'hidden')`);
    expect(await as(db, 'anon', `select rating from public.vendor_reviews('${ID.vendorA}', 'highest')`)).toEqual([{ rating: 3 }, { rating: 1 }]);
    expect(await as(db, 'anon', `select rating from public.vendor_reviews('${ID.vendorB}')`)).toEqual([]);
  });
});

describe('the shop reply and helpful votes', () => {
  it('only the reviewed shop can reply, and the reply can be replaced', async () => {
    await finish(ID.orderA);
    const id = await submit(ID.custA, ID.orderA, 4, 'Good');
    expect(await errorOf(db, ID.vendorA2, `select public.reply_to_review('${id}', 'Thanks')`)).toMatch(/review not found/);
    expect(await errorOf(db, ID.custA, `select public.reply_to_review('${id}', 'Thanks')`)).toMatch(/review not found/);
    expect(await errorOf(db, ID.vendorA, `select public.reply_to_review('${id}', '   ')`)).toMatch(/empty/);
    expect(await errorOf(db, ID.vendorA, `select public.reply_to_review('${id}', 'Thanks for choosing us')`)).toBeNull();
    expect((await as<{ vendor_reply: string }>(db, 'anon', listSql()))[0]?.vendor_reply).toBe('Thanks for choosing us');
    await as(db, ID.vendorA, `select public.reply_to_review('${id}', 'See you again')`);
    expect((await as<{ vendor_reply: string }>(db, 'anon', listSql()))[0]?.vendor_reply).toBe('See you again');
  });
  it('a helpful vote counts once, can be taken back, and not on your own review', async () => {
    await finish(ID.orderA);
    const id = await submit(ID.custA, ID.orderA, 4, 'Good');
    expect(await as(db, ID.custA2, `select public.set_review_helpful('${id}', true) as n`)).toEqual([{ n: 1 }]);
    expect(await as(db, ID.custA2, `select public.set_review_helpful('${id}', true) as n`)).toEqual([{ n: 1 }]);
    expect((await as<{ voted_by_me: boolean }>(db, ID.custA2, listSql()))[0]?.voted_by_me).toBe(true);
    expect((await as<{ voted_by_me: boolean }>(db, 'anon', listSql()))[0]?.voted_by_me).toBe(false);
    expect(await errorOf(db, ID.custA, `select public.set_review_helpful('${id}', true)`)).toMatch(/own review/);
    expect(await errorOf(db, ID.vendorA, `select public.set_review_helpful('${id}', true)`)).toMatch(/own review/);
    expect(await errorOf(db, 'anon', `select public.set_review_helpful('${id}', true)`)).not.toBeNull();
    expect(await as(db, ID.custA2, `select public.set_review_helpful('${id}', false) as n`)).toEqual([{ n: 0 }]);
  });
});

describe('reports and moderation', () => {
  const reviewed = async () => { await finish(ID.orderA); return submit(ID.custA, ID.orderA, 1, 'Awful'); };
  it('anyone signed in can report a review once, but not their own', async () => {
    const id = await reviewed();
    expect(await errorOf(db, ID.vendorA, `select public.report_review('${id}', 'fake', 'never came')`)).toBeNull();
    expect(await errorOf(db, ID.vendorA, `select public.report_review('${id}', 'fake', 'again')`)).toBeNull();
    expect(await as(db, ID.vendorA, 'select count(*)::int as n from review_reports')).toEqual([{ n: 1 }]);
    expect(await errorOf(db, ID.custA, `select public.report_review('${id}', 'spam', null)`)).toMatch(/own review/);
    expect(await errorOf(db, ID.vendorA, `select public.report_review('${id}', 'because', null)`)).toMatch(/unknown reason/);
    expect(await errorOf(db, 'anon', `select public.report_review('${id}', 'spam', null)`)).not.toBeNull();
    expect(await as(db, ID.custA2, 'select count(*)::int as n from review_reports')).toEqual([{ n: 0 }]);
  });
  it('franchise staff hide a reported review, other franchises and customers cannot', async () => {
    const id = await reviewed();
    await as(db, ID.vendorA, `select public.report_review('${id}', 'fake', null)`);
    await su(`insert into profiles (id, role, franchise_id, display_name, phone) values ('${STAFF_B}','franchise','${ID.fB}','Staff B','+668')`);
    const [report] = await as<{ id: string }>(db, ID.staffA, 'select id from review_reports');
    expect(await as(db, STAFF_B, 'select id from review_reports')).toEqual([]);
    expect(await errorOf(db, STAFF_B, `select public.resolve_review_report('${report!.id}', 'hide')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.custA2, `select public.resolve_review_report('${report!.id}', 'hide')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.staffA, `select public.resolve_review_report('${report!.id}', 'burn')`)).toMatch(/unknown action/);
    await as(db, ID.staffA, `select public.resolve_review_report('${report!.id}', 'hide')`);
    expect(await as(db, ID.staffA, 'select status from review_reports')).toEqual([{ status: 'hidden' }]);
    expect(await as(db, 'anon', listSql())).toEqual([]);
    expect(await as(db, 'anon', `select review_count from vendor_rating_stats where vendor_id = '${ID.vendorA}'`)).toEqual([{ review_count: 0 }]);
    expect(await as(db, ID.custA, 'select status from reviews')).toEqual([{ status: 'hidden' }]); // the author still sees it
    expect(await as(db, ID.vendorA, 'select count(*)::int as n from reviews')).toEqual([{ n: 0 }]);
  });
  it('dismissing a report leaves the review up', async () => {
    const id = await reviewed();
    await as(db, ID.vendorA, `select public.report_review('${id}', 'other', null)`);
    const [report] = await as<{ id: string }>(db, ID.master, 'select id from review_reports');
    await as(db, ID.master, `select public.resolve_review_report('${report!.id}', 'dismiss')`);
    expect(await as(db, ID.master, 'select status from review_reports')).toEqual([{ status: 'dismissed' }]);
    expect(await as(db, 'anon', 'select rating from public.vendor_reviews(\'' + ID.vendorA + '\')')).toEqual([{ rating: 1 }]);
  });
});

describe('a vendor rates a customer privately', () => {
  it('only the shop of a finished order, once, and only the shop and admins can read it', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.rate_customer('${ID.orderA}', 5, null)`)).toMatch(/after the order is done/);
    await finish(ID.orderA);
    expect(await errorOf(db, ID.vendorA2, `select public.rate_customer('${ID.orderA}', 5, null)`)).toMatch(/order not found/);
    expect(await errorOf(db, ID.custA, `select public.rate_customer('${ID.orderA}', 5, null)`)).toMatch(/order not found/);
    expect(await errorOf(db, ID.vendorA, `select public.rate_customer('${ID.orderA}', 9, null)`)).toMatch(/rating must be 1 to 5/);
    expect(await errorOf(db, ID.vendorA, `select public.rate_customer('${ID.orderA}', 4, 'Paid on time')`)).toBeNull();
    expect(await errorOf(db, ID.vendorA, `select public.rate_customer('${ID.orderA}', 5, null)`)).toMatch(/already rated/);
    expect(await as(db, ID.vendorA, 'select rating from customer_ratings')).toEqual([{ rating: 4 }]);
    expect(await as(db, ID.staffA, 'select rating from customer_ratings')).toEqual([{ rating: 4 }]);
    expect(await as(db, ID.custA, 'select rating from customer_ratings')).toEqual([]);
    expect(await as(db, ID.vendorA2, 'select rating from customer_ratings')).toEqual([]);
  });
});

describe('coins for reviews', () => {
  it('follow the rules the Master set, and nothing is paid without a rule', async () => {
    await finish(ID.orderA);
    const o2 = await doneOrder(ID.custA2);
    await submit(ID.custA2, o2, 5, 'Nice');
    const ledger = async () => (await db.query<{ user_id: string; reason: string; amount: number }>(`select user_id, reason, amount from token_ledger where reason like 'reward:review%' order by reason, user_id`)).rows;
    expect(await ledger()).toEqual([]);
    await su(`insert into reward_rules (action, audience, coins) values ('review_written','customer',5), ('review_with_photo','customer',3), ('review_5_star','vendor',7)`);
    await submit(ID.custA, ID.orderA, 5, 'Great', [], [`${ID.custA}/p1.jpg`]);
    expect(await ledger()).toEqual([
      { user_id: ID.vendorA, reason: 'reward:review_5_star', amount: 7 },
      { user_id: ID.custA, reason: 'reward:review_with_photo', amount: 3 },
      { user_id: ID.custA, reason: 'reward:review_written', amount: 5 },
    ]);
  });
});
