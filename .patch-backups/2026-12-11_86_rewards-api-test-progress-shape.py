"""Follow-up to 83: the rewards API test expects the new progress fields (coin value, badges), for an older database row and for a 0020 row.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_86_rewards-api-test-progress-shape.py"""
import sys, pathlib, os, shutil, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch as P, ROOT
p = P('2026-12-11_86_rewards-api-test-progress-shape')
p.replace_once('packages/supabase/src/rewards.test.ts', '    expect(await createRewardsApi(fake({ coins: 5, pending_coins: 1, xp: 2, level: 1, xp_for_next_level: 100 }).client).progress()).toEqual({ ok: true, data: { coins: 5, pendingCoins: 1, xp: 2, level: 1, xpForNextLevel: 100 } });', "    expect(await createRewardsApi(fake({ coins: 5, pending_coins: 1, xp: 2, level: 1, xp_for_next_level: 100 }).client).progress()).toEqual({ ok: true, data: { coins: 5, pendingCoins: 1, xp: 2, level: 1, xpForNextLevel: 100, coinsValueMinor: null, badges: [] } });\n    const withValue = await createRewardsApi(fake({ coins: 500, pending_coins: 0, xp: 0, level: 1, xp_for_next_level: 100, coins_value_minor: 500, currency: 'THB', badges: [{ code: 'regular', name_en: 'Regular', name_th: 'ขาประจำ', icon: 'star', awarded_at: '2026-12-11T00:00:00Z' }] }).client).progress();\n    expect(withValue.ok && withValue.data).toMatchObject({ coinsValueMinor: 500, badges: [{ code: 'regular', nameEn: 'Regular' }] });")
p.apply()
