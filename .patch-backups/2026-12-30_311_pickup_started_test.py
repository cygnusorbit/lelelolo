"""Patch 311 - One more test for Kitchen / BackStore: a pickup the vendor already started is handed over by Shop staff.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-30_311_pickup_started_test.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('311_pickup_started_test')

P = 'packages/db-tests/src/kitchenBackstore.test.ts'
BEFORE = "  it('photo files: Shop staff only for a pickup of their own shop'"
TEST = '''  it('a pickup the vendor already started in the vendor app can still be handed over, also without the code', async () => {
    const mint = await staffOf(ID.vendorA, '+66812345678');
    const id = await place();
    await answer(mint, id, true);
    expect(await errorOf(db, ID.vendorA, `update orders set status = 'started' where id = '${id}'`)).toBeNull();
    expect((await board(mint))!.orders[0]!.status).toBe('started');
    expect(await ready(mint, id)).toContain('illegal order transition');
    expect(await errorOf(db, mint, `select public.store_hand_over('${id}', '${id}/p.jpg')`)).toBeNull();
    const o = (await db.query<{ status: string; confirmed: boolean; n: number }>(`select status, completion_confirmed_at is not null as confirmed, proof_photo_count as n from orders where id = '${id}'`)).rows[0]!;
    expect(o).toEqual({ status: 'done', confirmed: false, n: 1 }); // without the code the customer still confirms it themselves
    expect(await errorOf(db, mint, `select public.store_hand_over('${id}', '${id}/q.jpg')`)).toContain('illegal order transition');
  });

'''
p.replace_once(P, BEFORE, TEST + BEFORE, done_if="a pickup the vendor already started")

p.apply()
