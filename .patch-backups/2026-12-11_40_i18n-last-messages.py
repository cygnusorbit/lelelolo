"""Phase 7: the four last English-only messages (photo too large, message too long x2, shop still loading) become catalog keys.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_40_i18n-last-messages.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("i18n-last-messages")
p.add("photo.tooLarge", "That photo is too large (5 MB at most)", "รูปนี้ใหญ่เกินไป (ไม่เกิน 5 MB)")
p.add("chat.tooLong", "Messages can be up to {{n}} characters", "ข้อความยาวได้ไม่เกิน {{n}} ตัวอักษร")
p.add("shop.stillLoading", "Still loading your shop. Please try again in a moment", "กำลังโหลดร้านของคุณ กรุณาลองอีกครั้งในอีกสักครู่")
p.replace_once("packages/supabase/src/photos.ts", "message: 'That photo is too large (5 MB at most)'", "message: translate('photo.tooLarge')")
p.replace_n("packages/supabase/src/chat.ts", "message: `Messages can be up to ${MAX_MESSAGE_LENGTH} characters`", "message: translate('chat.tooLong', { n: MAX_MESSAGE_LENGTH })", 2)
f = "apps/vendor/src/state/ShopSync.tsx"
p.import_i18n(f, "translate")
p.replace_once(f, "return 'Still loading your shop. Please try again in a moment';", "return translate('shop.stillLoading');")
p.finish()
