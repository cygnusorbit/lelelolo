import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("210_affiliate_rules_test")
p.replace_once("packages/db-tests/src/affiliates.test.ts",
"  it('more sign-ups in a day than the Master allows raises one flag;",
"""  it('no self-referral, and the first code used wins (MASTER_PLAN Release 1.1 rules)', async () => {
    await unapprove();
    const own = await apply(ID.vendorA2);
    await approve(ID.vendorA2, 1000);
    expect(await errorOf(db, ID.vendorA2, `select public.use_referral_code('${own}')`)).toContain('you cannot use your own code');
    const other = await apply(ID.custA);
    await approve(ID.custA, 1000);
    expect(await errorOf(db, ID.vendorB, `select public.use_referral_code('${other}')`)).toBeNull();
    expect(await errorOf(db, ID.vendorB, `select public.use_referral_code('${own}')`)).toContain('you already used a code');
    expect(await as(db, ID.vendorB, 'select public.my_referral_code() as c')).toEqual([{ c: other }]);
  });
  it('more sign-ups in a day than the Master allows raises one flag;""")
p.apply()
