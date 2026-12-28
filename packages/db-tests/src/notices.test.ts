import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });
const send = (who: string, franchise: string, title = 'Hello') => as<{ n: number }>(db, who, `select public.send_notice(${franchise}, '${title}', 'Body', 'สวัสดี', 'ข้อความ') as n`);
const mine = (who: string) => as<{ title: string; kind: string }>(db, who, `select title, kind from notifications where data ? 'noticeId'`);

describe('notices', () => {
  it('the Master reaches every customer; each gets a promotions notification', async () => {
    const [r] = await send(ID.master, 'null');
    expect(r!.n).toBe(3);
    expect(await mine(ID.custA)).toEqual([{ title: 'Hello', kind: 'promotions' }]);
    expect(await mine(ID.custB)).toHaveLength(1);
    expect(await mine(ID.vendorA)).toHaveLength(0);
  });
  it('franchise staff reach only their own franchise; nobody else can send', async () => {
    const [r] = await send(ID.staffA, `'${ID.fA}'`);
    expect(r!.n).toBe(2);
    expect(await mine(ID.custB)).toHaveLength(0);
    expect(await errorOf(db, ID.staffA, `select public.send_notice('${ID.fB}', 'x', '', 'y', '')`)).toContain('cannot send for this franchise');
    expect(await errorOf(db, ID.staffA, `select public.send_notice(null, 'x', '', 'y', '')`)).toContain('only the master');
    expect(await errorOf(db, ID.custA, `select public.send_notice('${ID.fA}', 'x', '', 'y', '')`)).toContain('cannot send');
  });
  it('the English title is needed (the Thai one is not) and at most 3 a day per audience', async () => {
    expect(await errorOf(db, ID.master, `select public.send_notice(null, ' ', '', 'y', '')`)).toContain('title in English');
    expect(await errorOf(db, ID.master, `select public.send_notice(null, 'only English', '', null, null)`)).toBeNull();
    await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false); delete from notices`);
    await send(ID.master, 'null', 'a'); await send(ID.master, 'null', 'b'); await send(ID.master, 'null', 'c');
    expect(await errorOf(db, ID.master, `select public.send_notice(null, 'd', '', 'y', '')`)).toContain('at most 3');
    expect(await as(db, ID.master, 'select id from notices')).toHaveLength(3);
    expect(await as(db, ID.custA, 'select id from notices')).toHaveLength(0);
  });
  it('a person deletes only their own notification', async () => {
    await send(ID.master, 'null');
    const [row] = await as<{ id: string }>(db, ID.custA, `select id from notifications where data ? 'noticeId'`);
    await as(db, ID.custA2, `select public.delete_my_notification('${row!.id}')`);
    expect(await mine(ID.custA)).toHaveLength(1);
    await as(db, ID.custA, `select public.delete_my_notification('${row!.id}')`);
    expect(await mine(ID.custA)).toHaveLength(0);
  });
});
