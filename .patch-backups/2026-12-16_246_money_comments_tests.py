"""Patch 246: wording of old comments, and a test for the end of day in a Country's time zone."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("246_money_comments_tests")
p.replace_once("packages/ui/src/AccountViews.tsx", "coins (with their baht value)", "coins (with their money value)")
p.replace_once("packages/types/src/rewardView.ts", "what the coins are worth in satang at today's rate", "what the coins are worth in minor units of the Country's currency at today's rate")
p.replace_once("packages/types/src/earnings.ts", "Money is in satang (minor units)", "Money is in minor units of the Country's currency")
p.replace_once("packages/types/src/booking.ts", "(Asia/Bangkok = 420)", "(Asia/Bangkok = 420, America/New_York = -300 or -240)")
p.replace_once("packages/types/src/booking.ts", "(Bangkok = +420)", "(+420 for Asia/Bangkok)")
p.replace_once("packages/types/src/money.test.ts", "import { activeTimeZone,", "import { endOfLocalDayIso, activeTimeZone,")
p.replace_once("packages/types/src/money.test.ts", "  it('switch distances to miles', () => {", """  it('end a day in the zone of the Country', () => {
    expect(endOfLocalDayIso('2026-12-31', 'Asia/Bangkok')).toBe('2026-12-31T23:59:59+07:00');
    expect(endOfLocalDayIso('2026-12-31', 'America/New_York')).toBe('2026-12-31T23:59:59-05:00');
    expect(endOfLocalDayIso('2026-07-01', 'America/New_York')).toBe('2026-07-01T23:59:59-04:00');
    expect(endOfLocalDayIso('2026-12-31', 'Asia/Kolkata')).toBe('2026-12-31T23:59:59+05:30');
    setCountrySettings(settings({ time_zone: 'Asia/Tokyo' }));
    expect(endOfLocalDayIso('2026-12-31')).toBe('2026-12-31T23:59:59+09:00');
  });
  it('switch distances to miles', () => {""")
p.apply()
