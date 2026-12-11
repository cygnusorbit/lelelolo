"""Fix (typecheck after 83): levelFraction asked for a whole Progress but reads only xp, level and xpForNextLevel; it now asks for just those, so new Progress fields do not break its callers.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_84_level-fraction-pick.py"""
import sys, pathlib, os, shutil, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch as P, ROOT
p = P('2026-12-11_84_level-fraction-pick')
p.replace_once('packages/types/src/rewardView.ts', 'export const levelFraction = (p: Progress): number => {', "export const levelFraction = (p: Pick<Progress, 'xp' | 'level' | 'xpForNextLevel'>): number => {")
p.apply()
