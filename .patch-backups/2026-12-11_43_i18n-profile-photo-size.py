"""Phase 7: found by the new coverage test. The profile photo upload still had English text and its own copy of the 5 MB limit.
It now uses MAX_PHOTO_BYTES from photos.ts (rule 16: reuse) and the catalog message photo.tooLarge.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_43_i18n-profile-photo-size.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("i18n-profile-photo-size")
f = "packages/supabase/src/shop.ts"
p.replace_once(f, "import { readWithFetch, type ReadFile } from './photos';", "import { MAX_PHOTO_BYTES, readWithFetch, type ReadFile } from './photos';")
p.replace_once(f, "if (bytes.byteLength > 5 * 1024 * 1024) return { ok: false, message: 'That photo is too large (5 MB at most)' };", "if (bytes.byteLength > MAX_PHOTO_BYTES) return { ok: false, message: translate('photo.tooLarge') };")
p.apply()
