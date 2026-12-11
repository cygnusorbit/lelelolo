"""Phase 7b step 3: request status, form-check messages, shop readiness text, store notices, weekday/month names and the API-layer
messages (photos, chat, auth, push...) move to message keys. English text is unchanged. Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_35_i18n-shared-messages.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("i18n-shared-messages")
D = "packages/i18n/src/"
T, S, V = "packages/types/src/", "packages/supabase/src/", "packages/vendor-core/src/"

CAT = [
 ("request.status.matched", "Provider chosen", "เลือกผู้ให้บริการแล้ว"), ("request.status.open", "Looking nearby", "กำลังหาผู้ให้บริการใกล้คุณ"), ("request.status.expired", "Expired", "หมดอายุ"),
 ("validation.chooseService", "Choose a service", "เลือกบริการ"), ("validation.noteMax", "Up to {{n}} characters", "ไม่เกิน {{n}} ตัวอักษร"),
 ("validation.shareLocation", "Share your location so providers know which area you are in", "แชร์ตำแหน่งของคุณเพื่อให้ผู้ให้บริการรู้ว่าคุณอยู่พื้นที่ไหน"),
 ("validation.priceBaht", "Enter the price in baht", "กรอกราคาเป็นบาท"), ("validation.minutesWhole", "Enter minutes as a whole number", "กรอกจำนวนนาทีเป็นจำนวนเต็ม"),
 ("validation.etaMin", "Arrival time is at least 1 minute", "เวลาที่จะไปถึงอย่างน้อย 1 นาที"), ("validation.etaMax", "Arrival time is at most 600 minutes", "เวลาที่จะไปถึงไม่เกิน 600 นาที"),
 ("validation.addTitle", "Add a title", "เพิ่มชื่อ"), ("validation.payMethod", "Choose at least one payment method", "เลือกวิธีชำระเงินอย่างน้อยหนึ่งวิธี"),
 ("validation.chooseOne", "Choose at least one service", "เลือกบริการอย่างน้อยหนึ่งรายการ"),
 ("validation.checkOrder", "Check your order and try again", "ตรวจสอบคำสั่งซื้อของคุณแล้วลองอีกครั้ง"), ("validation.checkRequest", "Check your request and try again", "ตรวจสอบคำขอของคุณแล้วลองอีกครั้ง"),
 ("validation.checkPriceTime", "Check the price and time", "ตรวจสอบราคาและเวลา"),
 ("blocker.shop_name", "Add your shop name", "เพิ่มชื่อร้านของคุณ"), ("blocker.category", "Choose a category", "เลือกหมวดหมู่"), ("blocker.profile_photo", "Add a profile photo", "เพิ่มรูปโปรไฟล์"),
 ("blocker.location", "Set your shop location", "ตั้งตำแหน่งร้านของคุณ"), ("blocker.offer", "Add at least one service or product", "เพิ่มบริการหรือสินค้าอย่างน้อยหนึ่งรายการ"),
 ("blocker.payment_method", "Choose how customers can pay", "เลือกวิธีที่ลูกค้าจ่ายเงินได้"), ("blocker.schedule", "Set your weekly hours", "ตั้งเวลาทำการรายสัปดาห์"),
 ("shop.sendFirst", "Send your shop for approval first", "ส่งร้านของคุณขออนุมัติก่อน"), ("shop.waiting", "Waiting for approval", "รออนุมัติ"),
 ("shop.rejected", "Your shop was not approved. Update it and send again", "ร้านของคุณไม่ได้รับอนุมัติ แก้ไขแล้วส่งอีกครั้ง"),
 ("shop.pickCategory", "Pick a category from the list", "เลือกหมวดหมู่จากรายการ"),
 ("store.finishDetails", "Finish your shop details before sending for approval", "กรอกรายละเอียดร้านให้ครบก่อนส่งขออนุมัติ"),
 ("store.setOffline", "You were set offline after a period of inactivity", "ระบบปิดสถานะออนไลน์ของคุณเพราะไม่ได้ใช้งานมาสักพัก"),
 ("err.cannotChangeOrder", "You cannot change this order", "คุณเปลี่ยนคำสั่งซื้อนี้ไม่ได้"), ("err.describeExtra", "Describe the extra charge in a few words", "อธิบายค่าบริการเพิ่มสั้น ๆ"),
 ("err.amountAboveZero", "Enter an amount above zero", "กรอกจำนวนเงินที่มากกว่าศูนย์"), ("err.cannotAnswerExtra", "You cannot answer this extra charge", "คุณตอบค่าบริการเพิ่มนี้ไม่ได้"),
 ("err.typeMessage", "Type a message first", "พิมพ์ข้อความก่อน"), ("err.invalidLocation", "Invalid location", "ตำแหน่งไม่ถูกต้อง"),
 ("photo.readFailedTake", "Could not read that photo. Please take or pick it again", "อ่านรูปนี้ไม่ได้ กรุณาถ่ายหรือเลือกใหม่"),
 ("photo.readFailedPick", "Could not read that photo. Please pick it again", "อ่านรูปนี้ไม่ได้ กรุณาเลือกใหม่"),
 ("photo.empty", "That photo is empty. Please pick another", "รูปนี้ว่างเปล่า กรุณาเลือกรูปอื่น"),
 ("photo.uploadFailed", "The photo could not be uploaded. Check your connection and try again", "อัปโหลดรูปไม่ได้ ตรวจสอบการเชื่อมต่อแล้วลองอีกครั้ง"),
 ("push.notSetUp", "Notifications are not set up for this build yet", "ยังไม่ได้ตั้งค่าการแจ้งเตือนสำหรับแอปเวอร์ชันนี้"),
 ("push.permissionFailed", "Could not ask for notification permission", "ขออนุญาตการแจ้งเตือนไม่ได้"),
 ("push.tokenFailed", "Could not get a notification token. Check your connection", "ขอรหัสการแจ้งเตือนไม่ได้ ตรวจสอบการเชื่อมต่อ"),
 ("auth.tooManyTries", "Too many tries. Please wait a minute and try again", "ลองหลายครั้งเกินไป กรุณารอสักครู่แล้วลองอีกครั้ง"),
 ("auth.codeWrong", "That code is not right or has expired. Request a new one", "รหัสไม่ถูกต้องหรือหมดอายุ กรุณาขอรหัสใหม่"),
 ("auth.checkPhone", "Check your phone number and try again", "ตรวจสอบหมายเลขโทรศัพท์แล้วลองอีกครั้ง"),
]
WEEKDAYS = [("Sun", "อา."), ("Mon", "จ."), ("Tue", "อ."), ("Wed", "พ."), ("Thu", "พฤ."), ("Fri", "ศ."), ("Sat", "ส.")]
MONTHS = [("Jan", "ม.ค."), ("Feb", "ก.พ."), ("Mar", "มี.ค."), ("Apr", "เม.ย."), ("May", "พ.ค."), ("Jun", "มิ.ย."), ("Jul", "ก.ค."), ("Aug", "ส.ค."), ("Sep", "ก.ย."), ("Oct", "ต.ค."), ("Nov", "พ.ย."), ("Dec", "ธ.ค.")]
for k, en, th in CAT: p.add(k, en, th)
for i, (en, th) in enumerate(WEEKDAYS): p.add(f"date.weekday.{i}", en, th)
for i, (en, th) in enumerate(MONTHS): p.add(f"date.month.{i + 1}", en, th)

# messageText understands "key|value" so a form check can carry one number
p.replace_once(D + "active.ts",
"export const messageText = (message: string | undefined, fallback: TranslationKey): string => (message === undefined ? translate(fallback) : isKey(message) ? translate(message) : message);",
"""export const messageText = (message: string | undefined, fallback: TranslationKey): string => {
  if (message === undefined) return translate(fallback);
  const [key = '', value] = message.split('|');
  return isKey(key) ? translate(key, value === undefined ? undefined : { n: value }) : message;
};""")

# ---- packages/types
p.import_i18n(T + "request.ts", "translate")
p.replace_once(T + "request.ts", "  r.status === 'matched' ? 'Provider chosen' : r.status === 'cancelled' ? 'Cancelled' : isRequestOpen(r, nowMs) ? 'Looking nearby' : 'Expired';",
  "  translate(r.status === 'matched' ? 'request.status.matched' : r.status === 'cancelled' ? 'order.status.cancelled' : isRequestOpen(r, nowMs) ? 'request.status.open' : 'request.status.expired');")
p.replace_once(T + "request.ts", "z.string().uuid('Choose a service')", "z.string().uuid('validation.chooseService')")
p.replace_once(T + "request.ts", "`Up to ${REQUEST_MAX_NOTE} characters`", "`validation.noteMax|${REQUEST_MAX_NOTE}`")
p.replace_once(T + "request.ts", "{ required_error: 'Share your location so providers know which area you are in' }", "{ required_error: 'validation.shareLocation' }")
p.replace_once(T + "request.ts", "z.number().int('Enter the price in baht').min(0, 'Enter the price in baht')", "z.number().int('validation.priceBaht').min(0, 'validation.priceBaht')")
p.replace_once(T + "request.ts", "z.number().int('Enter minutes as a whole number').min(1, 'Arrival time is at least 1 minute').max(600, 'Arrival time is at most 600 minutes')",
  "z.number().int('validation.minutesWhole').min(1, 'validation.etaMin').max(600, 'validation.etaMax')")
p.replace_once(T + "booking.ts", ".min(1, 'Choose at least one service')", ".min(1, 'validation.chooseOne')")
p.import_i18n(T + "booking.ts", "translate")
p.replace_once(T + "booking.ts", "const WEEKDAY_SHORT = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'] as const;\nconst MONTH_SHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'] as const;\n", "")
p.replace_once(T + "booking.ts", "`${WEEKDAY_SHORT[weekdayOf(day)]} ${day.day} ${MONTH_SHORT[day.month - 1]}`",
  "`${translate(`date.weekday.${weekdayOf(day)}` as TranslationKey)} ${day.day} ${translate(`date.month.${day.month}` as TranslationKey)}`")
p.replace_once(T + "booking.ts", "import { translate } from '@lelelolo/i18n';", "import { translate, type TranslationKey } from '@lelelolo/i18n';")

# ---- packages/vendor-core
p.import_i18n(V + "shop.ts", "labelMap, translate")
p.replace_once(V + "shop.ts", ".min(1, 'Add a title')", ".min(1, 'validation.addTitle')")
p.replace_once(V + "shop.ts", ".min(1, 'Choose at least one payment method')", ".min(1, 'validation.payMethod')")
p.replace_once(V + "shop.ts", """export const blockerText: Readonly<Record<PublishBlocker, string>> = {
  shop_name: 'Add your shop name',
  category: 'Choose a category',
  profile_photo: 'Add a profile photo',
  location: 'Set your shop location',
  offer: 'Add at least one service or product',
  payment_method: 'Choose how customers can pay',
  schedule: 'Set your weekly hours',
};""", """export const blockerText: Readonly<Record<PublishBlocker, string>> = labelMap({
  shop_name: 'blocker.shop_name', category: 'blocker.category', profile_photo: 'blocker.profile_photo', location: 'blocker.location',
  offer: 'blocker.offer', payment_method: 'blocker.payment_method', schedule: 'blocker.schedule',
});""")
p.replace_once(V + "shop.ts", "reason: 'Send your shop for approval first' }", "reason: translate('shop.sendFirst') }")
p.replace_once(V + "shop.ts", "reason: 'Waiting for approval' }", "reason: translate('shop.waiting') }")
p.replace_once(V + "shop.ts", "reason: 'Your shop was not approved. Update it and send again' }", "reason: translate('shop.rejected') }")
p.import_i18n(V + "store.ts", "translate")
p.replace_once(V + "store.ts", "notice: 'Finish your shop details before sending for approval'", "notice: translate('store.finishDetails')")
p.replace_once(V + "store.ts", "notice: 'You were set offline after a period of inactivity'", "notice: translate('store.setOffline')")
p.replace_once("packages/vendor-core/package.json", '"dependencies": { "@lelelolo/types": "*", "zod": "^3.23.8" }', '"dependencies": { "@lelelolo/i18n": "*", "@lelelolo/types": "*", "zod": "^3.23.8" }')

# ---- packages/supabase
p.replace_once("packages/supabase/package.json", '    "@lelelolo/types": "*",\n', '    "@lelelolo/i18n": "*",\n    "@lelelolo/types": "*",\n')
for f in ("auth", "chat", "hooks", "orders", "photos", "push", "requests", "result", "shop", "tracking"):
    p.import_i18n(S + f + ".ts", "translate" if f not in ("orders", "requests") else "messageText, translate")
p.replace_once(S + "auth.ts", "return 'Too many tries. Please wait a minute and try again'", "return translate('auth.tooManyTries')")
p.replace_once(S + "auth.ts", "return 'That code is not right or has expired. Request a new one'", "return translate('auth.codeWrong')")
p.replace_once(S + "auth.ts", "return 'Check your phone number and try again'", "return translate('auth.checkPhone')")
p.replace_once(S + "auth.ts", "  return 'Something went wrong. Please try again';\n};", "  return translate('err.generic');\n};")
p.replace_once(S + "chat.ts", "message: 'Type a message first'", "message: translate('err.typeMessage')")
p.replace_n(S + "hooks.ts", "return 'Please sign in first';", "return translate('err.signInFirst');", 2)
p.replace_once(S + "orders.ts", "parsed.error.issues[0]?.message ?? 'Check your order and try again'", "messageText(parsed.error.issues[0]?.message, 'validation.checkOrder')")
p.replace_once(S + "orders.ts", "message: 'You cannot change this order'", "message: translate('err.cannotChangeOrder')")
p.replace_once(S + "orders.ts", "message: 'Describe the extra charge in a few words'", "message: translate('err.describeExtra')")
p.replace_once(S + "orders.ts", "message: 'Enter an amount above zero'", "message: translate('err.amountAboveZero')")
p.replace_once(S + "orders.ts", "message: 'You cannot answer this extra charge'", "message: translate('err.cannotAnswerExtra')")
p.replace_once(S + "photos.ts", "message: 'Could not read that photo. Please take or pick it again'", "message: translate('photo.readFailedTake')")
p.replace_once(S + "photos.ts", "message: 'That photo is empty. Please pick another'", "message: translate('photo.empty')")
p.replace_once(S + "photos.ts", "message: 'The photo could not be uploaded. Check your connection and try again'", "message: translate('photo.uploadFailed')")
p.replace_once(S + "photos.ts", "message: 'Something went wrong. Please try again'", "message: translate('err.generic')")
p.replace_once(S + "push.ts", "message: 'Notifications are not set up for this build yet'", "message: translate('push.notSetUp')")
p.replace_once(S + "push.ts", "message: 'Could not ask for notification permission'", "message: translate('push.permissionFailed')")
p.replace_once(S + "push.ts", "message: 'Could not get a notification token. Check your connection'", "message: translate('push.tokenFailed')")
p.replace_once(S + "requests.ts", "parsed.error.issues[0]?.message ?? 'Check your request and try again'", "messageText(parsed.error.issues[0]?.message, 'validation.checkRequest')")
p.replace_once(S + "requests.ts", "parsed.error.issues[0]?.message ?? 'Check the price and time'", "messageText(parsed.error.issues[0]?.message, 'validation.checkPriceTime')")
p.replace_once(S + "result.ts", "message: 'Something went wrong. Please try again' })", "message: translate('err.generic') })")
p.replace_once(S + "shop.ts", "message: 'Pick a category from the list'", "message: translate('shop.pickCategory')")
p.replace_once(S + "shop.ts", "message: 'Could not read that photo. Please pick it again'", "message: translate('photo.readFailedPick')")
p.replace_once(S + "shop.ts", "message: 'That photo is empty. Please pick another'", "message: translate('photo.empty')")
p.replace_once(S + "shop.ts", "message: 'The photo could not be uploaded. Check your connection and try again'", "message: translate('photo.uploadFailed')")
p.replace_once(S + "tracking.ts", "message: 'Invalid location'", "message: translate('err.invalidLocation')")
p.finish()
