"""Phase 7c step 1: the shared UI components (order rows and details, tracking card, chat, phone sign-in, confirm dialog) and the distance/age
formatters speak Thai or English. They use translate() (the active language), and every screen that shows them also reads the language,
so they redraw on a switch. Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_36_i18n-ui-components.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("i18n-ui-components")
U, T = "packages/ui/src/", "packages/types/src/"
for k, en, th in [
 ("common.sending", "Sending…", "กำลังส่ง…"), ("common.send", "Send", "ส่ง"), ("common.goBack", "Go back", "ย้อนกลับ"),
 ("order.noTimeBooked", "No time booked", "ยังไม่ได้จองเวลา"), ("request.noDetails", "No details", "ไม่มีรายละเอียด"), ("request.budget", "budget {{amount}}", "งบ {{amount}}"),
 ("extra.proposed", "Waiting for the customer", "รอลูกค้าตอบรับ"), ("extra.approved", "Approved", "อนุมัติแล้ว"), ("extra.declined", "Declined", "ปฏิเสธแล้ว"),
 ("order.payWith", "Pay with: {{method}}", "ชำระด้วย: {{method}}"), ("order.ordered", "Ordered", "รายการที่สั่ง"), ("order.noItems", "No items listed", "ไม่มีรายการ"),
 ("order.extraCharges", "Extra charges", "ค่าบริการเพิ่ม"), ("order.total", "Total {{amount}}", "รวม {{amount}}"),
 ("order.priceLocked", "The price is locked when the order is placed. It only goes up when the customer approves an extra charge.", "ราคาถูกล็อกเมื่อสั่งซื้อ และจะเพิ่มขึ้นเมื่อลูกค้าอนุมัติค่าบริการเพิ่มเท่านั้น"),
 ("track.onTheWay", "Provider is on the way", "ผู้ให้บริการกำลังเดินทางมา"), ("track.waiting", "Waiting for the provider's location…", "กำลังรอตำแหน่งของผู้ให้บริการ…"),
 ("track.awayEta", "{{distance}} away · about {{minutes}} min", "ห่าง {{distance}} · ประมาณ {{minutes}} นาที"), ("track.live", "Live", "ตำแหน่งสด"),
 ("track.lastSeen", "Last seen {{age}}", "เห็นล่าสุด {{age}}"), ("track.estimate", "The estimate is a straight line at city speed, not a route.", "เวลาโดยประมาณคิดจากเส้นตรงด้วยความเร็วในเมือง ไม่ใช่เส้นทางจริง"),
 ("photo.photoOf", "{{label}} photo", "รูป{{label}}"), ("photo.loading", "Loading photo", "กำลังโหลดรูป"),
 ("chat.photoInChat", "Photo in chat", "รูปในแชต"), ("chat.photoFailed", "The photo could not be sent. Try again.", "ส่งรูปไม่ได้ ลองอีกครั้ง"),
 ("chat.empty", "No messages yet. Say hello.", "ยังไม่มีข้อความ ทักทายได้เลย"), ("chat.photo", "Photo", "รูป"), ("chat.message", "Message", "ข้อความ"), ("chat.typeMessage", "Type a message", "พิมพ์ข้อความ"),
 ("signin.notSetUp", "Sign-in is not set up yet. See readme.txt to connect Supabase.", "ยังไม่ได้ตั้งค่าการเข้าสู่ระบบ ดู readme.txt เพื่อเชื่อมต่อ Supabase"),
 ("signin.validPhone", "Enter a valid phone number", "กรอกหมายเลขโทรศัพท์ที่ถูกต้อง"), ("signin.sixDigit", "Enter the 6-digit code", "กรอกรหัส 6 หลัก"),
 ("signin.phoneNumber", "Phone number", "หมายเลขโทรศัพท์"), ("signin.sendCode", "Send code", "ส่งรหัส"), ("signin.codeSentTo", "We sent a code to {{phone}}", "เราส่งรหัสไปที่ {{phone}} แล้ว"),
 ("signin.sixDigitLabel", "6-digit code", "รหัส 6 หลัก"), ("signin.checking", "Checking…", "กำลังตรวจสอบ…"), ("signin.verify", "Verify and continue", "ยืนยันและดำเนินการต่อ"),
 ("signin.useDifferent", "Use a different number", "ใช้หมายเลขอื่น"),
 ("unit.meters", "{{n}} m", "{{n}} ม."), ("unit.km", "{{n}} km", "{{n}} กม."), ("time.secondsAgo", "{{n}} s ago", "{{n}} วินาทีที่แล้ว"), ("time.minutesAgo", "{{n}} min ago", "{{n}} นาทีที่แล้ว"),
]:
    p.add(k, en, th)

# tracking formatters
p.import_i18n(T + "tracking.ts", "translate")
p.replace_once(T + "tracking.ts", "  meters < 1000 ? `${Math.max(10, Math.round(meters / 10) * 10)} m` : `${(meters / 1000).toFixed(1)} km`;",
  "  meters < 1000 ? translate('unit.meters', { n: Math.max(10, Math.round(meters / 10) * 10) }) : translate('unit.km', { n: (meters / 1000).toFixed(1) });")
p.replace_once(T + "tracking.ts", "  return s < 60 ? `${s} s ago` : `${Math.floor(s / 60)} min ago`;",
  "  return s < 60 ? translate('time.secondsAgo', { n: s }) : translate('time.minutesAgo', { n: Math.floor(s / 60) });")

# OrderViews
f = U + "OrderViews.tsx"
p.replace_once(f, "import { colors, fontSizes, spacing } from '@lelelolo/tokens';", "import { labelMap, translate } from '@lelelolo/i18n';\nimport { colors, fontSizes, spacing } from '@lelelolo/tokens';")
p.replace_n(f, "{formatOrderTime(order) ?? 'No time booked'}", "{formatOrderTime(order) ?? translate('order.noTimeBooked')}", 2)
p.replace_once(f, "` · budget ${formatBaht(request.budgetMinor)}`", "` · ${translate('request.budget', { amount: formatBaht(request.budgetMinor) })}`")
p.replace_once(f, "{request.note.trim() === '' ? 'No details' : request.note}", "{request.note.trim() === '' ? translate('request.noDetails') : request.note}")
p.replace_once(f, "const extraStatusLabel = { proposed: 'Waiting for the customer', approved: 'Approved', declined: 'Declined' } as const;",
  "const extraStatusLabel = labelMap({ proposed: 'extra.proposed', approved: 'extra.approved', declined: 'extra.declined' });")
p.replace_once(f, "<Muted>Pay with: {paymentLabel[order.paymentMethod]}</Muted>", "<Muted>{translate('order.payWith', { method: paymentLabel[order.paymentMethod] })}</Muted>")
p.replace_once(f, "<Heading>Ordered</Heading>", "<Heading>{translate('order.ordered')}</Heading>")
p.replace_once(f, "<Muted>No items listed</Muted>", "<Muted>{translate('order.noItems')}</Muted>")
p.replace_once(f, "<Heading>Extra charges</Heading>", "<Heading>{translate('order.extraCharges')}</Heading>")
p.replace_once(f, ">Total {formatBaht(order.totalMinor)}</Text>", ">{translate('order.total', { amount: formatBaht(order.totalMinor) })}</Text>")
p.replace_once(f, "<Muted>The price is locked when the order is placed. It only goes up when the customer approves an extra charge.</Muted>", "<Muted>{translate('order.priceLocked')}</Muted>")

# TrackingViews
f = U + "TrackingViews.tsx"
p.replace_once(f, "import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';", "import { translate } from '@lelelolo/i18n';\nimport { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, ">Provider is on the way</Text>", ">{translate('track.onTheWay')}</Text>")
p.replace_once(f, ">Waiting for the provider's location…</Text>", ">{translate('track.waiting')}</Text>")
p.replace_once(f, ">{formatDistance(distanceM)} away · about {etaMinutes(distanceM)} min</Text>", ">{translate('track.awayEta', { distance: formatDistance(distanceM), minutes: etaMinutes(distanceM) })}</Text>")
p.replace_once(f, "{live ? 'Live' : `Last seen ${formatAge(updatedAtMs, nowMs)}`}", "{live ? translate('track.live') : translate('track.lastSeen', { age: formatAge(updatedAtMs, nowMs) })}")
p.replace_once(f, ">The estimate is a straight line at city speed, not a route.</Text>", ">{translate('track.estimate')}</Text>")
p.replace_once(f, "accessibilityLabel={`${p.label} photo`}", "accessibilityLabel={translate('photo.photoOf', { label: p.label })}")
p.replace_once(f, 'accessibilityLabel="Loading photo" style={{ width: sizes.avatar', "accessibilityLabel={translate('photo.loading')} style={{ width: sizes.avatar")

# ChatThread
f = U + "ChatThread.tsx"
p.replace_once(f, "import { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';", "import { translate } from '@lelelolo/i18n';\nimport { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, 'accessibilityLabel="Photo in chat"', "accessibilityLabel={translate('chat.photoInChat')}")
p.replace_once(f, 'accessibilityLabel="Loading photo"', "accessibilityLabel={translate('photo.loading')}")
p.replace_once(f, "setError('The photo could not be sent. Try again.');", "setError(translate('chat.photoFailed'));")
p.replace_once(f, ">No messages yet. Say hello.</Text>", ">{translate('chat.empty')}</Text>")
p.replace_once(f, '<Button label="Photo"', "<Button label={translate('chat.photo')}")
p.replace_once(f, 'accessibilityLabel="Message"', "accessibilityLabel={translate('chat.message')}")
p.replace_once(f, 'placeholder="Type a message"', "placeholder={translate('chat.typeMessage')}")
p.replace_once(f, "label={busy ? 'Sending…' : 'Send'}", "label={busy ? translate('common.sending') : translate('common.send')}")

# PhoneSignIn
f = U + "PhoneSignIn.tsx"
p.replace_once(f, "import { colors, fontSizes } from '@lelelolo/tokens';", "import { translate } from '@lelelolo/i18n';\nimport { colors, fontSizes } from '@lelelolo/tokens';")
p.replace_once(f, ">Sign-in is not set up yet. See readme.txt to connect Supabase.</Text>", ">{translate('signin.notSetUp')}</Text>")
p.replace_once(f, "setError('Enter a valid phone number')", "setError(translate('signin.validPhone'))")
p.replace_once(f, "setError('Enter the 6-digit code')", "setError(translate('signin.sixDigit'))")
p.replace_once(f, '<TextField label="Phone number"', "<TextField label={translate('signin.phoneNumber')}")
p.replace_once(f, "label={busy ? 'Sending…' : 'Send code'}", "label={busy ? translate('common.sending') : translate('signin.sendCode')}")
p.replace_once(f, ">We sent a code to {sentTo}</Text>", ">{translate('signin.codeSentTo', { phone: sentTo })}</Text>")
p.replace_once(f, '<TextField label="6-digit code"', "<TextField label={translate('signin.sixDigitLabel')}")
p.replace_once(f, "label={busy ? 'Checking…' : 'Verify and continue'}", "label={busy ? translate('signin.checking') : translate('signin.verify')}")
p.replace_once(f, '<Button label="Use a different number"', "<Button label={translate('signin.useDifferent')}")

# confirm dialog
f = U + "confirm.ts"
p.replace_once(f, "import { Alert, Platform } from 'react-native';", "import { Alert, Platform } from 'react-native';\nimport { translate } from '@lelelolo/i18n';")
p.replace_once(f, "{ text: 'Go back', style: 'cancel'", "{ text: translate('common.goBack'), style: 'cancel'")
p.finish()
