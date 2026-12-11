"""Phase 7b step 2: order status/payment/photo labels, provider action buttons and the server-error sentences move to message keys.
Same constants and functions, same English text, now also Thai. Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_34_i18n-order-labels-errors.py"""
import re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch, ROOT

p = I18nPatch("i18n-order-labels-errors")
F = "packages/types/src/orderView.ts"

# ---- catalog (key, English, Thai) ----
for k, en, th in [
    ("order.status.requested", "Waiting for the provider", "รอผู้ให้บริการตอบรับ"), ("order.status.accepted", "Accepted", "รับคำสั่งแล้ว"),
    ("order.status.on_the_way", "On the way", "กำลังเดินทางมา"), ("order.status.arrived", "Arrived", "มาถึงแล้ว"),
    ("order.status.started", "In progress", "กำลังดำเนินการ"), ("order.status.done", "Done", "เสร็จแล้ว"), ("order.status.cancelled", "Cancelled", "ยกเลิกแล้ว"),
    ("pay.cash", "Cash", "เงินสด"), ("pay.bank_transfer", "Bank transfer", "โอนเงิน"), ("pay.promptpay", "PromptPay", "พร้อมเพย์"),
    ("photo.before", "Before", "ก่อนทำงาน"), ("photo.after", "After", "หลังทำงาน"), ("photo.proof", "Proof of work", "หลักฐานการทำงาน"),
    ("action.accept", "Accept", "รับงาน"), ("action.decline", "Decline", "ปฏิเสธ"), ("action.onMyWay", "On my way", "กำลังเดินทางไป"),
    ("action.startWork", "Start work", "เริ่มทำงาน"), ("action.cancelOrder", "Cancel order", "ยกเลิกคำสั่ง"),
    ("action.arrived", "I have arrived", "ฉันมาถึงแล้ว"), ("action.markDone", "Mark as done", "ทำเสร็จแล้ว"), ("action.proofFirst", "Add a proof photo first", "เพิ่มรูปหลักฐานก่อน"),
    ("shopMissing.shopName", "shop name", "ชื่อร้าน"), ("shopMissing.category", "category", "หมวดหมู่"), ("shopMissing.profilePhoto", "profile photo", "รูปโปรไฟล์"),
    ("shopMissing.shopLocation", "shop location", "ตำแหน่งร้าน"), ("shopMissing.weeklyHours", "weekly hours", "เวลาทำการ"), ("shopMissing.service", "a service or product", "บริการหรือสินค้า"),
    ("err.shopMissing", "Add your {{what}} before sending for approval", "เพิ่ม{{what}}ของคุณก่อนส่งขออนุมัติ"),
    ("err.generic", "Something went wrong. Please try again", "เกิดข้อผิดพลาด กรุณาลองอีกครั้ง"),
]:
    p.add(k, en, th)

ERR = [  # (English as it appears in the file, key, Thai)
    ("That time was just taken. Please pick another time", "err.slotTaken", "เวลานั้นมีคนจองไปแล้ว กรุณาเลือกเวลาอื่น"),
    ("The provider is not working at that time. Pick a time inside their hours", "err.notWorking", "ผู้ให้บริการไม่ได้ทำงานในเวลานั้น กรุณาเลือกเวลาในช่วงเวลาทำการ"),
    ("Pick a time that has not passed yet", "err.pastTime", "กรุณาเลือกเวลาที่ยังไม่ผ่านไป"),
    ("That booking would run past midnight. Pick an earlier time", "err.pastMidnight", "การจองนี้จะเลยเที่ยงคืน กรุณาเลือกเวลาที่เร็วกว่านี้"),
    ("This provider is not in your area yet", "err.notInArea", "ผู้ให้บริการรายนี้ยังไม่อยู่ในพื้นที่ของคุณ"),
    ("This provider is not available right now", "err.notAvailable", "ผู้ให้บริการรายนี้ไม่ว่างในขณะนี้"),
    ("Please sign in first", "err.signInFirst", "กรุณาเข้าสู่ระบบก่อน"),
    ("Only customer accounts can do this", "err.customersOnly", "เฉพาะบัญชีลูกค้าเท่านั้นที่ทำได้"),
    ("Add a proof photo before marking the job done", "err.proofRequired", "เพิ่มรูปหลักฐานก่อนทำเครื่องหมายว่างานเสร็จ"),
    ("This order has already moved on. Refresh and try again", "err.orderMovedOn", "คำสั่งนี้เปลี่ยนสถานะไปแล้ว รีเฟรชแล้วลองอีกครั้ง"),
    ("This extra charge was already answered", "err.extraAnswered", "ค่าบริการเพิ่มนี้ถูกตอบรับหรือปฏิเสธไปแล้ว"),
    ("That service is no longer offered", "err.serviceGone", "บริการนี้ไม่มีให้บริการแล้ว"),
    ("This request is no longer open", "err.requestClosed", "คำขอนี้ปิดแล้ว"),
    ("That offer is no longer available", "err.offerGone", "ข้อเสนอนี้ไม่สามารถใช้ได้แล้ว"),
    ("You already have 3 open requests. Cancel one to start another", "err.tooManyRequests", "คุณมีคำขอที่เปิดอยู่ 3 รายการแล้ว ยกเลิกหนึ่งรายการเพื่อเริ่มรายการใหม่"),
    ("This service cannot be requested instantly. Open the provider and order instead", "err.notInstant", "บริการนี้ขอแบบทันทีไม่ได้ กรุณาเปิดหน้าผู้ให้บริการแล้วสั่งซื้อแทน"),
    ("That request or offer could not be found", "err.notFound", "ไม่พบคำขอหรือข้อเสนอนี้"),
    ("Enter the arrival time in minutes, from 1 to 600", "err.badArrival", "กรอกเวลาที่จะไปถึงเป็นนาที ตั้งแต่ 1 ถึง 600"),
    ("Only customer accounts can make a request", "err.customersRequest", "เฉพาะบัญชีลูกค้าเท่านั้นที่สร้างคำขอได้"),
    ("Only provider accounts can answer requests", "err.providersAnswer", "เฉพาะบัญชีผู้ให้บริการเท่านั้นที่ตอบคำขอได้"),
    ("You can add photos once you have arrived, until the job is done", "err.photosWindow", "คุณเพิ่มรูปได้หลังจากมาถึงแล้ว จนกว่างานจะเสร็จ"),
    ("Only the provider of this order can add photos", "err.photosProviderOnly", "เฉพาะผู้ให้บริการของคำสั่งนี้เท่านั้นที่เพิ่มรูปได้"),
    ("This order already has the maximum number of photos", "err.photosMax", "คำสั่งนี้มีรูปครบจำนวนสูงสุดแล้ว"),
    ("That photo could not be saved. Please pick it again", "err.photoBad", "บันทึกรูปนี้ไม่ได้ กรุณาเลือกใหม่"),
    ("Choose a quantity between 1 and 99", "err.quantity", "เลือกจำนวนระหว่าง 1 ถึง 99"),
    ("Your shop must be approved before you can go online", "err.approveFirst", "ร้านของคุณต้องได้รับอนุมัติก่อนจึงจะเปิดรับงานได้"),
    ("Only your franchise can approve a shop", "err.franchiseApproves", "เฉพาะแฟรนไชส์ของคุณเท่านั้นที่อนุมัติร้านได้"),
    ("Choose a category first", "err.chooseCategory", "เลือกหมวดหมู่ก่อน"),
    ("Every service needs a title", "err.serviceTitle", "ทุกบริการต้องมีชื่อ"),
    ("Choose at least one payment method for every service", "err.paymentMethod", "เลือกวิธีชำระเงินอย่างน้อยหนึ่งวิธีสำหรับทุกบริการ"),
    ("Check your weekly hours: each opening time must be before its closing time", "err.weeklyHours", "ตรวจสอบเวลาทำการ เวลาเปิดต้องมาก่อนเวลาปิดในทุกวัน"),
    ("Check the price of your services", "err.price", "ตรวจสอบราคาบริการของคุณ"),
    ("Your account is not linked to a city yet. Please contact support", "err.noFranchise", "บัญชีของคุณยังไม่ได้เชื่อมกับเมือง กรุณาติดต่อฝ่ายสนับสนุน"),
    ("Only the master account can do this", "err.masterOnly", "เฉพาะบัญชีหลักเท่านั้นที่ทำได้"),
    ("This account type cannot be changed here", "err.roleFixed", "ไม่สามารถเปลี่ยนประเภทบัญชีนี้ที่นี่ได้"),
    ("Choose a franchise first", "err.chooseFranchise", "เลือกแฟรนไชส์ก่อน"),
    ("No account was found with that phone number", "err.noUserPhone", "ไม่พบบัญชีที่ใช้หมายเลขโทรศัพท์นี้"),
    ("The commission rate must be between 0% and 20%", "err.rate", "อัตราค่าคอมมิชชันต้องอยู่ระหว่าง 0% ถึง 20%"),
    ("That code was not found. Check it and try again", "err.codeNotFound", "ไม่พบรหัสนี้ ตรวจสอบแล้วลองอีกครั้ง"),
    ("You cannot use your own code", "err.ownCode", "คุณใช้รหัสของตัวเองไม่ได้"),
    ("You already used a code", "err.codeUsed", "คุณใช้รหัสไปแล้ว"),
    ("Only provider accounts can use an affiliate code", "err.providersCode", "เฉพาะบัญชีผู้ให้บริการเท่านั้นที่ใช้รหัสพันธมิตรได้"),
    ("Codes can only be used before your shop is approved", "err.codeBeforeApproval", "ใช้รหัสได้เฉพาะก่อนที่ร้านของคุณจะได้รับอนุมัติ"),
    ("That commission was not found or is already paid", "err.commissionPaid", "ไม่พบค่าคอมมิชชันนี้ หรือจ่ายไปแล้ว"),
    ("Enter the payment amount and its reference", "err.paymentRef", "กรอกจำนวนเงินที่จ่ายและเลขอ้างอิง"),
    ("That affiliate was not found", "err.affiliateNotFound", "ไม่พบพันธมิตรรายนี้"),
    ("You do not have access to this page", "err.noAccess", "คุณไม่มีสิทธิ์เข้าหน้านี้"),
]
for en, key, th in ERR:
    p.add(key, en, th)
by_en = {en: key for en, key, _ in ERR}

src = (ROOT / F).read_text(encoding="utf-8")
if "translate(" in src and "err.slotTaken" in src:
    print("orderView.ts already converted")
else:
    # error rules block
    m = re.search(r"  const rules: readonly \(readonly \[RegExp, string\]\)\[\] = \[\n(.*?)\n  \];\n(.*?)\n\};\n", src, re.S)
    if not m: p.abort("could not find the friendlyOrderError rules block")
    block, tail = m.group(0), None
    new_block = block
    seen = set()
    for en, key, _ in ERR:
        lit = "'" + en.replace("'", "\\'") + "'"
        if block.count(lit) != 1: p.abort(f"error text not found exactly once: {en}")
        new_block = new_block.replace(lit, f"'{key}'")
        seen.add(en)
    leftover = re.findall(r",\s*'([A-Z][^']+)'\],", new_block)
    if leftover: p.abort(f"rules still have English text: {leftover}")
    new_block = new_block.replace("readonly (readonly [RegExp, string])[] = [", "readonly (readonly [RegExp, TranslationKey])[] = [")
    new_block = new_block.replace("  if (missing?.[1]) return `Add your ${missing[1]} before sending for approval`;",
        "  if (missing?.[1]) return translate('err.shopMissing', { what: missingItem(missing[1]) });")
    new_block = new_block.replace("  return hit ? hit[1] : 'Something went wrong. Please try again';", "  return translate(hit ? hit[1] : 'err.generic');")
    p.replace_once(F, block, new_block)

    p.replace_once(F, "export const photoLabel: Readonly<Record<(typeof photoKinds)[number], string>> = { before: 'Before', after: 'After', proof: 'Proof of work' };",
        "export const photoLabel: Readonly<Record<(typeof photoKinds)[number], string>> = labelMap({ before: 'photo.before', after: 'photo.after', proof: 'photo.proof' });")
    p.replace_once(F, """export const statusLabel: Readonly<Record<OrderStatus, string>> = {
  requested: 'Waiting for the provider', accepted: 'Accepted', on_the_way: 'On the way', arrived: 'Arrived',
  started: 'In progress', done: 'Done', cancelled: 'Cancelled',
};
export const paymentLabel = { cash: 'Cash', bank_transfer: 'Bank transfer', promptpay: 'PromptPay' } as const;""",
"""export const statusLabel: Readonly<Record<OrderStatus, string>> = labelMap({
  requested: 'order.status.requested', accepted: 'order.status.accepted', on_the_way: 'order.status.on_the_way', arrived: 'order.status.arrived',
  started: 'order.status.started', done: 'order.status.done', cancelled: 'order.status.cancelled',
});
export const paymentLabel = labelMap({ cash: 'pay.cash', bank_transfer: 'pay.bank_transfer', promptpay: 'pay.promptpay' });

/** The six things the database can say are missing before a shop can be approved, as message keys. */
const missingItems: Readonly<Record<string, TranslationKey>> = {
  'shop name': 'shopMissing.shopName', category: 'shopMissing.category', 'profile photo': 'shopMissing.profilePhoto',
  'shop location': 'shopMissing.shopLocation', 'weekly hours': 'shopMissing.weeklyHours', 'a service or product': 'shopMissing.service',
};
const missingItem = (name: string): string => { const key = missingItems[name.trim().toLowerCase()]; return key ? translate(key) : name; };""")
    p.replace_once(F, """export const vendorActions = (status: OrderStatus, proofPhotoCount: number): OrderAction[] => {
  const next: Readonly<Record<OrderStatus, readonly OrderAction[]>> = {
    requested: [{ to: 'accepted', label: 'Accept' }, { to: 'cancelled', label: 'Decline' }],
    accepted: [{ to: 'on_the_way', label: 'On my way' }, { to: 'started', label: 'Start work' }, { to: 'cancelled', label: 'Cancel order' }],
    on_the_way: [{ to: 'arrived', label: 'I have arrived' }, { to: 'cancelled', label: 'Cancel order' }],
    arrived: [{ to: 'started', label: 'Start work' }, { to: 'cancelled', label: 'Cancel order' }],
    started: [
      proofPhotoCount >= 1 ? { to: 'done', label: 'Mark as done' } : { to: 'done', label: 'Mark as done', blockedReason: 'Add a proof photo first' },
      { to: 'cancelled', label: 'Cancel order' },
    ],""",
"""export const vendorActions = (status: OrderStatus, proofPhotoCount: number): OrderAction[] => {
  const cancel: OrderAction = { to: 'cancelled', label: translate('action.cancelOrder') };
  const next: Readonly<Record<OrderStatus, readonly OrderAction[]>> = {
    requested: [{ to: 'accepted', label: translate('action.accept') }, { to: 'cancelled', label: translate('action.decline') }],
    accepted: [{ to: 'on_the_way', label: translate('action.onMyWay') }, { to: 'started', label: translate('action.startWork') }, cancel],
    on_the_way: [{ to: 'arrived', label: translate('action.arrived') }, cancel],
    arrived: [{ to: 'started', label: translate('action.startWork') }, cancel],
    started: [
      proofPhotoCount >= 1 ? { to: 'done', label: translate('action.markDone') } : { to: 'done', label: translate('action.markDone'), blockedReason: translate('action.proofFirst') },
      cancel,
    ],""")
    p.replace_once(F, "import { z } from 'zod';", "import { z } from 'zod';\nimport { labelMap, translate, type TranslationKey } from '@lelelolo/i18n';")

p.replace_once("packages/types/package.json", '"dependencies": { "zod": "^3.23.8" }', '"dependencies": { "@lelelolo/i18n": "*", "zod": "^3.23.8" }')
p.finish()
