"""Fix: db-tests typecheck failed in src/reviews.test.ts (TS18048 'row' is possibly 'undefined', lines 19-20).
Root cause: tsconfig.base.json has noUncheckedIndexedAccess, and doneOrder used .rows[0] without a check.
The same file's submit() hid the same case with a non-null '!'. Both now go through firstRow(), which
throws a clear error naming the query instead of passing undefined along.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_58_reviews-test-typecheck.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("2026-12-11_58_reviews-test-typecheck")
F = "packages/db-tests/src/reviews.test.ts"

p.replace_once(F,
"""/** A finished order between a customer and vendor A. */
const doneOrder = async (customer: string): Promise<string> => {
  const row = (await db.query<{ id: string }>(`insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor) values ('${ID.fA}','${customer}','${ID.vendorA}',10000) returning id`)).rows[0];
  await finish(row.id);
""",
"""/** The first row of a query that must return one; fails the test with a clear message when it returns none. */
const firstRow = <T>(rows: readonly T[], what: string): T => {
  const row = rows[0];
  if (row === undefined) throw new Error(`${what} returned no row`);
  return row;
};
/** A finished order between a customer and vendor A. */
const doneOrder = async (customer: string): Promise<string> => {
  const row = firstRow((await db.query<{ id: string }>(`insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor) values ('${ID.fA}','${customer}','${ID.vendorA}',10000) returning id`)).rows, 'insert into orders');
  await finish(row.id);
""")

p.replace_once(F,
"""  (await as<{ id: string }>(db, who, submitSql(order, rating, body, tags, photos)))[0]!.id;""",
"""  firstRow(await as<{ id: string }>(db, who, submitSql(order, rating, body, tags, photos)), 'submit_review').id;""")

p.apply()
