"""Phase 7d: the vendor app screens (orders, order detail, profile, requests, catalog, schedule, shop home, titles) use useT() so they redraw on a language switch.
catalog.tsx drops its private PAYMENT_LABEL and reuses paymentLabel from @lelelolo/types (project rule 16).
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_39_i18n-vendor-screens.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("i18n-vendor-screens")
A = "apps/vendor/app/"
for k, en, th in [
 # orders
 ("vo.notConnected", "Not connected to Supabase yet, so there are no orders to show. See readme.txt to connect.", "ยังไม่ได้เชื่อมต่อ Supabase จึงไม่มีคำสั่งให้แสดง ดู readme.txt เพื่อเชื่อมต่อ"),
 ("vo.waiting", "{{n}} waiting for your answer", "{{n}} รายการรอคำตอบจากคุณ"), ("vo.empty", "No orders yet. Go online so customers can find you.", "ยังไม่มีคำสั่ง เปิดออนไลน์เพื่อให้ลูกค้าหาคุณเจอ"),
 ("vo.itemTitle", "Customer order", "คำสั่งของลูกค้า"),
 # order detail
 ("vd.amountFormat", "Enter the amount in baht, for example 200", "กรอกจำนวนเงินเป็นบาท เช่น 200"), ("vd.noPhoto", "No photo was added", "ไม่ได้เพิ่มรูป"),
 ("vd.photoFailed", "The photo could not be added. Try again.", "เพิ่มรูปไม่ได้ ลองอีกครั้ง"), ("vd.nextStep", "Next step", "ขั้นตอนถัดไป"),
 ("vd.shareDenied", "Allow location so the customer can see you coming", "อนุญาตตำแหน่งเพื่อให้ลูกค้าเห็นว่าคุณกำลังมา"),
 ("vd.shareFailed", "Could not share your location. Keep the app open and check your connection", "แชร์ตำแหน่งไม่ได้ เปิดแอปค้างไว้และตรวจสอบการเชื่อมต่อ"),
 ("vd.sharing", "Sharing your location with the customer until you arrive", "กำลังแชร์ตำแหน่งให้ลูกค้าจนกว่าคุณจะถึง"), ("vd.shareStarting", "Starting location sharing…", "กำลังเริ่มแชร์ตำแหน่ง…"),
 ("vd.proofNeeded", "A proof photo is needed before you can mark the order as done.", "ต้องมีรูปหลักฐานก่อนจึงจะทำเครื่องหมายว่างานเสร็จได้"),
 ("vd.uploading", "Uploading…", "กำลังอัปโหลด…"), ("vd.addPhoto", "Add {{kind}} photo", "เพิ่มรูป{{kind}}"),
 ("vd.extraTitle", "Ask for an extra charge", "ขอค่าบริการเพิ่ม"), ("vd.extraNote", "The customer must approve it before the total changes.", "ลูกค้าต้องอนุมัติก่อนยอดรวมจึงจะเปลี่ยน"),
 ("vd.whatFor", "What for", "สำหรับอะไร"), ("vd.amountBaht", "Amount in baht", "จำนวนเงินเป็นบาท"), ("vd.sendToCustomer", "Send to customer", "ส่งให้ลูกค้า"), ("vd.chatCustomer", "Chat with the customer", "แชตกับลูกค้า"),
 # profile
 ("vp.allowLocation", "Allow location access, or stand at your shop and try again", "อนุญาตการเข้าถึงตำแหน่ง หรือไปที่ร้านแล้วลองอีกครั้ง"), ("vp.locationSaved", "Shop location saved", "บันทึกตำแหน่งร้านแล้ว"),
 ("vp.locationFailed", "Could not find your location. Try again outdoors or check that location is on", "หาตำแหน่งของคุณไม่เจอ ลองอีกครั้งกลางแจ้งหรือตรวจสอบว่าเปิดตำแหน่งอยู่"),
 ("vp.allowPhotos", "Allow photo access to add a picture", "อนุญาตการเข้าถึงรูปภาพเพื่อเพิ่มรูป"), ("vp.shopName", "Shop name", "ชื่อร้าน"), ("vp.category", "Category", "หมวดหมู่"),
 ("vp.sampleCategories", "Sample categories: connect Supabase to load the live list", "หมวดหมู่ตัวอย่าง: เชื่อมต่อ Supabase เพื่อโหลดรายการจริง"),
 ("vp.shopLocation", "Shop location (where customers find you)", "ตำแหน่งร้าน (ที่ลูกค้าหาคุณเจอ)"), ("vp.locationSet", "Set: {{lat}}, {{lng}}", "ตั้งค่าแล้ว: {{lat}}, {{lng}}"), ("vp.notSet", "Not set yet", "ยังไม่ได้ตั้งค่า"),
 ("vp.updateLocation", "Update to where I am now", "อัปเดตเป็นตำแหน่งปัจจุบัน"), ("vp.useLocation", "Use where I am now", "ใช้ตำแหน่งปัจจุบัน"),
 ("vp.profilePhoto", "Profile photo (required)", "รูปโปรไฟล์ (จำเป็น)"), ("vp.yourPhoto", "Your profile photo", "รูปโปรไฟล์ของคุณ"), ("vp.changePhoto", "Change photo", "เปลี่ยนรูป"), ("vp.addPhoto", "Add photo", "เพิ่มรูป"),
 # requests
 ("vr.priceFormat", "Enter your price in baht, for example 400", "กรอกราคาของคุณเป็นบาท เช่น 400"),
 ("vr.line", "About {{distance}} away (area only) · {{method}}{{budget}} · {{time}} left", "ห่างประมาณ {{distance}} (เฉพาะบริเวณ) · {{method}}{{budget}} · เหลือ {{time}}"),
 ("vr.budget", " · budget {{amount}}", " · งบ {{amount}}"), ("vr.chosen", "The customer chose you. Open Orders.", "ลูกค้าเลือกคุณแล้ว เปิดคำสั่ง"), ("vr.declined", "The customer chose someone else.", "ลูกค้าเลือกผู้ให้บริการรายอื่น"),
 ("vr.yourPrice", "Your price in baht", "ราคาของคุณเป็นบาท"), ("vr.minutes", "Minutes to arrive", "เวลาเดินทางถึง (นาที)"),
 ("vr.update", "Update my offer", "อัปเดตข้อเสนอ"), ("vr.again", "Offer again", "เสนออีกครั้ง"), ("vr.send", "Send offer", "ส่งข้อเสนอ"), ("vr.withdraw", "Withdraw my offer", "ถอนข้อเสนอ"),
 ("vr.goOnline", "Go online with an approved shop to see requests near you.", "เปิดออนไลน์ด้วยร้านที่ได้รับอนุมัติเพื่อดูคำขอใกล้คุณ"), ("vr.backToShop", "Back to my shop", "กลับไปที่ร้านของฉัน"),
 ("vr.none", "No open requests near you right now. This list refreshes by itself.", "ตอนนี้ไม่มีคำขอที่เปิดอยู่ใกล้คุณ รายการนี้รีเฟรชเอง"), ("vr.service", "Service", "บริการ"),
 # catalog
 ("vc.loc.at_customer", "I come to you", "ฉันไปหาคุณ"), ("vc.loc.at_vendor", "You come to me", "คุณมาหาฉัน"), ("vc.loc.either", "Either", "ได้ทั้งสองแบบ"), ("vc.loc.vendor_delivers", "I deliver", "ฉันจัดส่งให้"), ("vc.loc.online", "Online", "ออนไลน์"),
 ("vc.priceFormat", "Enter the price in baht, for example 350", "กรอกราคาเป็นบาท เช่น 350"), ("vc.minutesFormat", "Enter how long it takes in whole minutes, for example 60", "กรอกเวลาที่ใช้เป็นจำนวนนาทีเต็ม เช่น 60"),
 ("vc.checkDetails", "Check the details", "ตรวจสอบรายละเอียด"), ("vc.from", "from ", "เริ่มต้น "), ("vc.minShort", " · {{n}} min", " · {{n}} นาที"),
 ("vc.shown", "Shown to customers", "แสดงให้ลูกค้าเห็น"), ("vc.hidden", "Hidden", "ซ่อนอยู่"), ("vc.remove", "Remove", "ลบ"),
 ("vc.addTitle", "Add a service or product", "เพิ่มบริการหรือสินค้า"), ("vc.title", "Title", "ชื่อ"), ("vc.priceBaht", "Price in baht", "ราคาเป็นบาท"),
 ("vc.duration", "How long it takes, in minutes (optional)", "เวลาที่ใช้เป็นนาที (ไม่บังคับ)"), ("vc.isFrom", "Price is a starting price (from)", "ราคานี้เป็นราคาเริ่มต้น"),
 ("vc.where", "Where it happens", "ทำที่ไหน"), ("vc.howPay", "How customers can pay", "ลูกค้าชำระเงินได้อย่างไร"), ("vc.add", "Add", "เพิ่ม"),
 # schedule
 ("vs.intro", "Customers see you as \"available now\" only when you are online and inside these hours.", "ลูกค้าจะเห็นว่าคุณ \"พร้อมให้บริการตอนนี้\" ก็ต่อเมื่อคุณออนไลน์และอยู่ในช่วงเวลาเหล่านี้"),
 ("vs.dayOpen", "{{day}}: open", "{{day}}: เปิด"), ("vs.dayClosed", "{{day}}: closed", "{{day}}: ปิด"), ("vs.from", "From {{time}}", "ตั้งแต่ {{time}}"), ("vs.to", "To {{time}}", "ถึง {{time}}"),
 ("vs.minus30", "−30 min", "−30 นาที"), ("vs.plus30", "+30 min", "+30 นาที"), ("vs.copyAll", "Copy {{day}} hours to every day", "คัดลอกเวลาของ{{day}}ไปทุกวัน"),
 ("day.full.0", "Sunday", "วันอาทิตย์"), ("day.full.1", "Monday", "วันจันทร์"), ("day.full.2", "Tuesday", "วันอังคาร"), ("day.full.3", "Wednesday", "วันพุธ"), ("day.full.4", "Thursday", "วันพฤหัสบดี"), ("day.full.5", "Friday", "วันศุกร์"), ("day.full.6", "Saturday", "วันเสาร์"),
 # shop home
 ("vh.myShop", "My shop", "ร้านของฉัน"), ("vh.beta", "Beta · everything is free for now", "เบต้า · ทุกอย่างฟรีในตอนนี้"),
 ("vh.unconfigured", "Not connected to Supabase yet, so nothing is sent online. Your shop is saved on this phone. See readme.txt to connect.", "ยังไม่ได้เชื่อมต่อ Supabase จึงไม่มีอะไรถูกส่งออนไลน์ ร้านของคุณบันทึกไว้ในโทรศัพท์เครื่องนี้ ดู readme.txt เพื่อเชื่อมต่อ"),
 ("vh.online", "Online: customers can find you", "ออนไลน์: ลูกค้าหาคุณเจอ"), ("vh.offline", "Offline: hidden from the map", "ออฟไลน์: ซ่อนจากแผนที่"),
 ("vh.approval.draft", "Not sent for approval yet", "ยังไม่ได้ส่งขออนุมัติ"), ("vh.approval.pending", "Waiting for approval", "รอการอนุมัติ"), ("vh.approval.approved", "Approved", "อนุมัติแล้ว"),
 ("vh.approval.rejected", "Not approved. Update your shop and send again", "ไม่ได้รับอนุมัติ อัปเดตร้านแล้วส่งอีกครั้ง"),
 ("vh.saving", "Saving…", "กำลังบันทึก…"), ("vh.saved", "Saved online", "บันทึกออนไลน์แล้ว"), ("vh.toFinish", "To finish", "สิ่งที่ต้องทำให้เสร็จ"), ("vh.sendApproval", "Send for approval", "ส่งขออนุมัติ"),
 ("vh.orders", "Orders", "คำสั่ง"), ("vh.requestsNear", "Requests near me", "คำขอใกล้ฉัน"), ("vh.shopProfile", "Shop profile", "โปรไฟล์ร้าน"), ("vh.services", "Services and products", "บริการและสินค้า"), ("vh.hours", "Weekly hours", "เวลาทำการรายสัปดาห์"),
 ("vh.requests", "Requests", "คำขอ"),
]:
    p.add(k, en, th)

I = "import { colors, fontSizes, spacing } from '@lelelolo/tokens';"
# ---- orders/index.tsx
f = A + "orders/index.tsx"
p.replace_once(f, I, "import { useT } from '@lelelolo/i18n';\n" + I)
p.replace_once(f, "  const router = useRouter();\n  const { orders", "  const router = useRouter();\n  const t = useT();\n  const { orders")
p.replace_once(f, ">Not connected to Supabase yet, so there are no orders to show. See readme.txt to connect.</Text>", ">{t('vo.notConnected')}</Text>")
p.replace_once(f, ">{waiting} waiting for your answer</Text>", ">{t('vo.waiting', { n: waiting })}</Text>")
p.replace_once(f, ">No orders yet. Go online so customers can find you.</Text>", ">{t('vo.empty')}</Text>")
p.replace_once(f, 'title="Customer order"', "title={t('vo.itemTitle')}")
p.replace_once(f, '<Button label="Refresh"', "<Button label={t('common.refresh')}")

# ---- orders/[id].tsx
f = A + "orders/[id].tsx"
p.replace_once(f, I, "import { useT } from '@lelelolo/i18n';\n" + I)
p.replace_once(f, "  const router = useRouter();\n  const apis = useApis();", "  const router = useRouter();\n  const t = useT();\n  const apis = useApis();")
p.replace_once(f, "{error ?? 'Loading…'}", "{error ?? t('common.loading')}")
p.replace_once(f, "confirmAction(`${a.label}?`, 'This cannot be undone.', a.label)", "confirmAction(`${a.label}?`, t('c.order.cannotUndo'), a.label)")
p.replace_once(f, "setProblem('Enter the amount in baht, for example 200')", "setProblem(t('vd.amountFormat'))")
p.replace_once(f, "setProblem('No photo was added')", "setProblem(t('vd.noPhoto'))")
p.replace_once(f, "setProblem('The photo could not be added. Try again.')", "setProblem(t('vd.photoFailed'))")
p.replace_once(f, ">Next step</Text>", ">{t('vd.nextStep')}</Text>")
p.replace_once(f, "{share === 'denied' ? 'Allow location so the customer can see you coming' : share === 'failed' ? 'Could not share your location. Keep the app open and check your connection' : share === 'sharing' ? 'Sharing your location with the customer until you arrive' : 'Starting location sharing…'}",
  "{share === 'denied' ? t('vd.shareDenied') : share === 'failed' ? t('vd.shareFailed') : share === 'sharing' ? t('vd.sharing') : t('vd.shareStarting')}")
p.replace_once(f, ">Photos</Text>", ">{t('common.photos')}</Text>")
p.replace_once(f, ">A proof photo is needed before you can mark the order as done.</Text>", ">{t('vd.proofNeeded')}</Text>")
p.replace_once(f, "label={uploading ? 'Uploading…' : `Add ${photoLabel[k].toLowerCase()} photo`}", "label={uploading ? t('vd.uploading') : t('vd.addPhoto', { kind: photoLabel[k].toLowerCase() })}")
p.replace_once(f, ">Ask for an extra charge</Text>", ">{t('vd.extraTitle')}</Text>")
p.replace_once(f, ">The customer must approve it before the total changes.</Text>", ">{t('vd.extraNote')}</Text>")
p.replace_once(f, '<TextField label="What for"', "<TextField label={t('vd.whatFor')}")
p.replace_once(f, '<TextField label="Amount in baht"', "<TextField label={t('vd.amountBaht')}")
p.replace_once(f, '<Button label="Send to customer"', "<Button label={t('vd.sendToCustomer')}")
p.replace_once(f, '<Button label="Chat with the customer"', "<Button label={t('vd.chatCustomer')}")

# ---- profile.tsx
f = A + "profile.tsx"
p.replace_once(f, "import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';", "import { useT } from '@lelelolo/i18n';\nimport { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, "export default function Profile() {\n", "export default function Profile() {\n  const t = useT();\n")
p.replace_once(f, "setLocationMessage('Allow location access, or stand at your shop and try again')", "setLocationMessage(t('vp.allowLocation'))")
p.replace_once(f, "setLocationMessage('Shop location saved')", "setLocationMessage(t('vp.locationSaved'))")
p.replace_once(f, "setLocationMessage('Could not find your location. Try again outdoors or check that location is on')", "setLocationMessage(t('vp.locationFailed'))")
p.replace_once(f, "setPhotoError('Allow photo access to add a picture')", "setPhotoError(t('vp.allowPhotos'))")
p.replace_once(f, '<TextField label="Shop name"', "<TextField label={t('vp.shopName')}")
p.replace_once(f, ">Category</Text>", ">{t('vp.category')}</Text>")
p.replace_once(f, ">Sample categories: connect Supabase to load the live list</Text>", ">{t('vp.sampleCategories')}</Text>")
p.replace_once(f, ">Shop location (where customers find you)</Text>", ">{t('vp.shopLocation')}</Text>")
p.replace_once(f, "{state.location ? `Set: ${state.location.lat.toFixed(4)}, ${state.location.lng.toFixed(4)}` : 'Not set yet'}", "{state.location ? t('vp.locationSet', { lat: state.location.lat.toFixed(4), lng: state.location.lng.toFixed(4) }) : t('vp.notSet')}")
p.replace_once(f, "label={state.location ? 'Update to where I am now' : 'Use where I am now'}", "label={state.location ? t('vp.updateLocation') : t('vp.useLocation')}")
p.replace_once(f, ">Profile photo (required)</Text>", ">{t('vp.profilePhoto')}</Text>")
p.replace_once(f, 'accessibilityLabel="Your profile photo"', "accessibilityLabel={t('vp.yourPhoto')}")
p.replace_once(f, "label={photoShown ? 'Change photo' : 'Add photo'}", "label={photoShown ? t('vp.changePhoto') : t('vp.addPhoto')}")

# ---- requests.tsx
f = A + "requests.tsx"
p.replace_once(f, I, "import { useT } from '@lelelolo/i18n';\n" + I)
p.replace_once(f, "  const apis = useApis();\n  const [price, setPrice]", "  const t = useT();\n  const apis = useApis();\n  const [price, setPrice]")
p.replace_once(f, "setProblem('Enter your price in baht, for example 400')", "setProblem(t('vr.priceFormat'))")
p.replace_once(f, "        About {formatDistance(request.distanceM)} away (area only) · {paymentLabel[request.paymentMethod]}{request.budgetMinor !== null ? ` · budget ${formatBaht(request.budgetMinor)}` : ''} · {formatCountdown(requestSecondsLeft(request.expiresAtMs, nowMs))} left\n",
  "        {t('vr.line', { distance: formatDistance(request.distanceM), method: paymentLabel[request.paymentMethod], budget: request.budgetMinor !== null ? t('vr.budget', { amount: formatBaht(request.budgetMinor) }) : '', time: formatCountdown(requestSecondsLeft(request.expiresAtMs, nowMs)) })}\n")
p.replace_once(f, ">The customer chose you. Open Orders.</Text>", ">{t('vr.chosen')}</Text>")
p.replace_once(f, ">The customer chose someone else.</Text>", ">{t('vr.declined')}</Text>")
p.replace_once(f, '<TextField label="Your price in baht"', "<TextField label={t('vr.yourPrice')}")
p.replace_once(f, '<TextField label="Minutes to arrive"', "<TextField label={t('vr.minutes')}")
p.replace_once(f, "label={busy ? 'Sending…' : offered ? 'Update my offer' : withdrawn ? 'Offer again' : 'Send offer'}", "label={busy ? t('common.sending') : offered ? t('vr.update') : withdrawn ? t('vr.again') : t('vr.send')}")
p.replace_once(f, '<Button label="Withdraw my offer"', "<Button label={t('vr.withdraw')}")
p.replace_once(f, "  const router = useRouter();\n  const { state } = useVendor();", "  const router = useRouter();\n  const t = useT();\n  const { state } = useVendor();")
p.replace_once(f, ">Go online with an approved shop to see requests near you.</Text>", ">{t('vr.goOnline')}</Text>")
p.replace_once(f, '<Button label="Back to my shop"', "<Button label={t('vr.backToShop')}")
p.replace_once(f, ">No open requests near you right now. This list refreshes by itself.</Text>", ">{t('vr.none')}</Text>")
p.replace_once(f, "?.name ?? 'Service'}", "?.name ?? t('vr.service')}")

# ---- catalog.tsx
f = A + "catalog.tsx"
p.replace_once(f, "import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';\nimport { paymentMethods, serviceLocations, type PaymentMethodValue, type ServiceLocationValue } from '@lelelolo/types';",
  "import { labelMap, useT } from '@lelelolo/i18n';\nimport { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';\nimport { paymentLabel, paymentMethods, serviceLocations, type PaymentMethodValue, type ServiceLocationValue } from '@lelelolo/types';")
p.replace_once(f, "const LOCATION_LABEL: Readonly<Record<ServiceLocationValue, string>> = {\n  at_customer: 'I come to you', at_vendor: 'You come to me', either: 'Either', vendor_delivers: 'I deliver', online: 'Online',\n};\nconst PAYMENT_LABEL: Readonly<Record<PaymentMethodValue, string>> = { cash: 'Cash', bank_transfer: 'Bank transfer', promptpay: 'PromptPay QR' };\n",
  "const LOCATION_LABEL: Readonly<Record<ServiceLocationValue, string>> = labelMap({\n  at_customer: 'vc.loc.at_customer', at_vendor: 'vc.loc.at_vendor', either: 'vc.loc.either', vendor_delivers: 'vc.loc.vendor_delivers', online: 'vc.loc.online',\n});\n")
p.replace_once(f, "export default function Catalog() {\n", "export default function Catalog() {\n  const t = useT();\n")
p.replace_once(f, "setError('Enter the price in baht, for example 350')", "setError(t('vc.priceFormat'))")
p.replace_once(f, "setError('Enter how long it takes in whole minutes, for example 60')", "setError(t('vc.minutesFormat'))")
p.replace_once(f, "?? 'Check the details')", "?? t('vc.checkDetails'))")
p.replace_once(f, ">{o.priceIsFrom ? 'from ' : ''}฿{minorToBaht(o.priceMinor)}{o.durationMinutes ? ` · ${o.durationMinutes} min` : ''} · {LOCATION_LABEL[o.serviceLocation]}</Text>",
  ">{o.priceIsFrom ? t('vc.from') : ''}฿{minorToBaht(o.priceMinor)}{o.durationMinutes ? t('vc.minShort', { n: o.durationMinutes }) : ''} · {LOCATION_LABEL[o.serviceLocation]}</Text>")
p.replace_once(f, "label={o.active ? 'Shown to customers' : 'Hidden'}", "label={o.active ? t('vc.shown') : t('vc.hidden')}")
p.replace_once(f, '<Button label="Remove"', "<Button label={t('vc.remove')}")
p.replace_once(f, ">Add a service or product</Text>", ">{t('vc.addTitle')}</Text>")
p.replace_once(f, '<TextField label="Title"', "<TextField label={t('vc.title')}")
p.replace_once(f, '<TextField label="Price in baht"', "<TextField label={t('vc.priceBaht')}")
p.replace_once(f, '<TextField label="How long it takes, in minutes (optional)"', "<TextField label={t('vc.duration')}")
p.replace_once(f, 'label="Price is a starting price (from)"', "label={t('vc.isFrom')}")
p.replace_once(f, ">Where it happens</Text>", ">{t('vc.where')}</Text>")
p.replace_once(f, ">How customers can pay</Text>", ">{t('vc.howPay')}</Text>")
p.replace_once(f, "label={PAYMENT_LABEL[m]}", "label={paymentLabel[m]}")
p.replace_once(f, '<Button label="Add" onPress={add} />', "<Button label={t('vc.add')} onPress={add} />")

# ---- schedule.tsx
f = A + "schedule.tsx"
p.replace_once(f, "import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';", "import { useT, type TranslationKey } from '@lelelolo/i18n';\nimport { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, "const STEP_MIN = 30;\n", "const STEP_MIN = 30;\nconst DAY_NAME_KEYS: readonly TranslationKey[] = ['day.full.0', 'day.full.1', 'day.full.2', 'day.full.3', 'day.full.4', 'day.full.5', 'day.full.6'];\n")
p.replace_once(f, "export default function Schedule() {\n", "export default function Schedule() {\n  const t = useT();\n")
p.replace_once(f, "Customers see you as \"available now\" only when you are online and inside these hours.</Text>", "{t('vs.intro')}</Text>")
p.replace_once(f, "        const open = day.length > 0;\n", "        const open = day.length > 0;\n        const dayName = t(DAY_NAME_KEYS[weekday] ?? 'day.full.0');\n")
p.replace_once(f, "label={`${name}: ${open ? 'open' : 'closed'}`}", "label={t(open ? 'vs.dayOpen' : 'vs.dayClosed', { day: dayName })}")
p.replace_once(f, ">From {s.start}</Text>", ">{t('vs.from', { time: s.start })}</Text>")
p.replace_once(f, ">To {s.end}</Text>", ">{t('vs.to', { time: s.end })}</Text>")
p.replace_n(f, 'label="−30 min"', "label={t('vs.minus30')}", 2)
p.replace_n(f, 'label="+30 min"', "label={t('vs.plus30')}", 2)
p.replace_once(f, "label={`Copy ${name} hours to every day`}", "label={t('vs.copyAll', { day: dayName })}")

# ---- index.tsx (shop home)
f = A + "index.tsx"
p.replace_once(f, I.replace("{ colors, fontSizes, spacing }", "{ colors, fontSizes, radius, sizes, spacing }"), "import { useT } from '@lelelolo/i18n';\nimport { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, "const APPROVAL_TEXT = { draft: 'Not sent for approval yet', pending: 'Waiting for approval', approved: 'Approved', rejected: 'Not approved. Update your shop and send again' } as const;",
  "const APPROVAL_TEXT = labelMap({ draft: 'vh.approval.draft', pending: 'vh.approval.pending', approved: 'vh.approval.approved', rejected: 'vh.approval.rejected' });")
p.replace_once(f, "import { useT } from '@lelelolo/i18n';", "import { labelMap, useT } from '@lelelolo/i18n';")
p.replace_once(f, "  const router = useRouter();\n  const { status } = useAuth();", "  const router = useRouter();\n  const t = useT();\n  const { status } = useAuth();")
p.replace_once(f, "title={state.shopName.trim() || 'My shop'}", "title={state.shopName.trim() || t('vh.myShop')}")
p.replace_once(f, ">Beta · everything is free for now</Text>", ">{t('vh.beta')}</Text>")
p.replace_once(f, ">Not connected to Supabase yet, so nothing is sent online. Your shop is saved on this phone. See readme.txt to connect.</Text>", ">{t('vh.unconfigured')}</Text>")
p.replace_once(f, "label={state.online ? 'Online: customers can find you' : 'Offline: hidden from the map'}", "label={state.online ? t('vh.online') : t('vh.offline')}")
p.replace_once(f, "{sync.saving ? 'Saving…' : 'Saved online'}", "{sync.saving ? t('vh.saving') : t('vh.saved')}")
p.replace_once(f, ">To finish</Text>", ">{t('vh.toFinish')}</Text>")
p.replace_once(f, "label={busy ? 'Sending…' : 'Send for approval'}", "label={busy ? t('common.sending') : t('vh.sendApproval')}")
p.replace_once(f, '<Button label="Orders"', "<Button label={t('vh.orders')}")
p.replace_once(f, '<Button label="Requests near me"', "<Button label={t('vh.requestsNear')}")
p.replace_once(f, '<Button label="Shop profile"', "<Button label={t('vh.shopProfile')}")
p.replace_once(f, '<Button label="Services and products"', "<Button label={t('vh.services')}")
p.replace_once(f, '<Button label="Weekly hours"', "<Button label={t('vh.hours')}")

# ---- layout titles
f = A + "_layout.tsx"
p.replace_once(f, "import { I18nProvider } from '@lelelolo/i18n';", "import { I18nProvider, useT } from '@lelelolo/i18n';")
p.replace_once(f, "export default function RootLayout() {\n  return (\n    <I18nProvider storage={AsyncStorage}>\n    <AuthProvider>\n      <VendorProvider>\n        <PushRegistration />\n        <StatusBar style=\"auto\" />\n        <Stack screenOptions={{ headerShown: true }}>\n",
  "/** The screen titles live inside the provider so they change with the language. */\nconst Screens = () => {\n  const t = useT();\n  return (\n        <Stack screenOptions={{ headerShown: true }}>\n")
p.replace_once(f, "options={{ title: 'My shop' }}", "options={{ title: t('vh.myShop') }}")
p.replace_once(f, "options={{ title: 'Sign in' }}", "options={{ title: t('common.signIn') }}")
p.replace_once(f, "options={{ title: 'Shop profile' }}", "options={{ title: t('vh.shopProfile') }}")
p.replace_once(f, "options={{ title: 'Services and products' }}", "options={{ title: t('vh.services') }}")
p.replace_once(f, "options={{ title: 'Weekly hours' }}", "options={{ title: t('vh.hours') }}")
p.replace_once(f, '<Stack.Screen name="orders/index" options={{ title: \'Orders\' }} />', "<Stack.Screen name=\"orders/index\" options={{ title: t('vh.orders') }} />")
p.replace_once(f, '<Stack.Screen name="orders/[id]" options={{ title: \'Order\' }} />', "<Stack.Screen name=\"orders/[id]\" options={{ title: t('c.title.order') }} />")
p.replace_once(f, "options={{ title: 'Chat' }}", "options={{ title: t('c.title.chat') }}")
p.replace_once(f, "options={{ title: 'Requests' }}", "options={{ title: t('vh.requests') }}")
p.replace_once(f, "        </Stack>\n      </VendorProvider>\n    </AuthProvider>\n    </I18nProvider>\n  );\n}\n",
  "        </Stack>\n  );\n};\n\nexport default function RootLayout() {\n  return (\n    <I18nProvider storage={AsyncStorage}>\n      <AuthProvider>\n        <VendorProvider>\n          <PushRegistration />\n          <StatusBar style=\"auto\" />\n          <Screens />\n        </VendorProvider>\n      </AuthProvider>\n    </I18nProvider>\n  );\n}\n")
p.finish()
