"""Follow-up to 84: the levelFraction test passes only the three fields the function reads.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_85_level-fraction-test-inputs.py"""
import sys, pathlib, os, shutil, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch as P, ROOT
p = P('2026-12-11_85_level-fraction-test-inputs')
p.replace_once('packages/types/src/rewardView.test.ts', 'levelFraction({ coins: 0, pendingCoins: 0, xp: 0, level: 1, xpForNextLevel: 100 })', 'levelFraction({ xp: 0, level: 1, xpForNextLevel: 100 })')
p.replace_once('packages/types/src/rewardView.test.ts', 'levelFraction({ coins: 0, pendingCoins: 0, xp: 50, level: 1, xpForNextLevel: 100 })', 'levelFraction({ xp: 50, level: 1, xpForNextLevel: 100 })')
p.replace_once('packages/types/src/rewardView.test.ts', 'levelFraction({ coins: 0, pendingCoins: 0, xp: 250, level: 2, xpForNextLevel: 400 })', 'levelFraction({ xp: 250, level: 2, xpForNextLevel: 400 })')
p.apply()
