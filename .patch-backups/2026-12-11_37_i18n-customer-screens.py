"""Phase 7c: the customer app screens (order, request, requests, orders detail, home, chat, layout titles) use useT() so they redraw on a language switch.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_37_i18n-customer-screens.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("i18n-customer-screens")
A = "apps/customer/app/"
for k, en, th in [
 ("common.loading", "Loading…", "กำลังโหลด…"), ("common.signIn", "Sign in", "เข้าสู่ระบบ"), ("common.cancelRequest", "Cancel request", "ยกเลิกคำขอ"),
 ("common.approve", "Approve", "อนุมัติ"), ("common.decline", "Decline", "ปฏิเสธ"), ("common.photos", "Photos", "รูปภาพ"),
 # order detail
 ("c.order.cancelTitle", "Cancel this order?", "ยกเลิกคำสั่งนี้หรือไม่"), ("c.order.cannotUndo", "This cannot be undone.", "ย้อนกลับไม่ได้"),
 ("c.order.chat", "Chat with the provider", "แชตกับผู้ให้บริการ"),
 # place order
 ("c.place.title", "Order from {{name}}", "สั่งจาก {{name}}"), ("c.place.providerFallback", "provider", "ผู้ให้บริการ"),
 ("c.place.sample", "This is a sample provider, so it cannot take orders. Real providers appear once the app is connected to Supabase (see readme.txt).", "นี่คือผู้ให้บริการตัวอย่าง จึงรับคำสั่งไม่ได้ ผู้ให้บริการจริงจะแสดงเมื่อแอปเชื่อมต่อ Supabase แล้ว (ดู readme.txt)"),
 ("c.place.unconfigured", "Not connected to Supabase yet, so orders cannot be placed. See readme.txt to connect.", "ยังไม่ได้เชื่อมต่อ Supabase จึงสั่งไม่ได้ ดู readme.txt เพื่อเชื่อมต่อ"),
 ("c.place.signInToOrder", "Sign in to place an order.", "เข้าสู่ระบบเพื่อสั่งบริการ"), ("c.place.noServices", "This provider has not listed any services yet.", "ผู้ให้บริการรายนี้ยังไม่ได้ลงรายการบริการ"),
 ("c.place.chooseServices", "Choose services", "เลือกบริการ"), ("c.place.priceDuration", "{{price}} · {{minutes}} min", "{{price}} · {{minutes}} นาที"),
 ("c.place.quantity", "Quantity {{n}}", "จำนวน {{n}}"), ("c.place.when", "When", "เมื่อไหร่"), ("c.place.bookSlot", "Book a time slot", "จองช่วงเวลา"),
 ("c.place.takesAbout", "This job takes about {{minutes}} minutes", "งานนี้ใช้เวลาประมาณ {{minutes}} นาที"), ("c.place.noFreeTimes", "No free times on this day. Try another day.", "วันนี้ไม่มีเวลาว่าง ลองเลือกวันอื่น"),
 ("c.place.noTimeBooked", "No time is booked. Agree a time with the provider in chat.", "ยังไม่ได้จองเวลา ตกลงเวลากับผู้ให้บริการในแชต"),
 ("c.place.payment", "Payment", "การชำระเงิน"), ("c.place.location", "Location", "ตำแหน่ง"), ("c.place.shareLocation", "Share my location with this order", "แชร์ตำแหน่งของฉันกับคำสั่งนี้"),
 ("c.place.roughArea", "The provider sees only your rough area until they accept.", "ผู้ให้บริการจะเห็นเพียงบริเวณคร่าว ๆ ของคุณจนกว่าจะรับงาน"),
 ("c.place.locationOff", "Location is off. You can agree an address in chat.", "ปิดตำแหน่งอยู่ คุณตกลงที่อยู่กันในแชตได้"),
 ("c.place.priceLocked", "The price is locked when you order. Extra charges need your approval.", "ราคาถูกล็อกเมื่อคุณสั่ง ค่าบริการเพิ่มต้องได้รับอนุมัติจากคุณ"),
 ("c.place.placing", "Placing order…", "กำลังสั่ง…"), ("c.place.placeOrder", "Place order", "สั่งบริการ"),
 # new request
 ("c.new.signInToSend", "Sign in to send a request.", "เข้าสู่ระบบเพื่อส่งคำขอ"), ("c.new.chooseService", "Choose a service", "เลือกบริการ"),
 ("c.new.budgetFormat", "Enter the budget in baht, for example 500", "กรอกงบเป็นบาท เช่น 500"), ("c.new.turnOnLocation", "Turn on location so providers know which area you are in", "เปิดตำแหน่งเพื่อให้ผู้ให้บริการรู้ว่าคุณอยู่บริเวณไหน"),
 ("c.new.intro", "Nearby providers can answer for {{minutes}} minutes. They only see the area you are in, not your exact spot, until you choose one.", "ผู้ให้บริการใกล้เคียงตอบได้ภายใน {{minutes}} นาที พวกเขาจะเห็นเพียงบริเวณที่คุณอยู่ ไม่ใช่จุดที่แน่นอน จนกว่าคุณจะเลือกหนึ่งราย"),
 ("c.new.whatNeed", "What do you need?", "คุณต้องการอะไร"), ("c.new.noService", "No service can be requested right now.", "ขณะนี้ยังขอบริการไม่ได้"),
 ("c.new.details", "Details", "รายละเอียด"), ("c.new.detailsHint", "For example: the kitchen tap is leaking", "เช่น ก๊อกน้ำในครัวรั่ว"),
 ("c.new.budget", "Budget in baht (optional)", "งบเป็นบาท (ไม่บังคับ)"), ("c.new.payWith", "Pay with", "ชำระด้วย"), ("c.new.send", "Send request", "ส่งคำขอ"),
 # request detail
 ("c.req.cancelTitle", "Cancel this request?", "ยกเลิกคำขอนี้หรือไม่"), ("c.req.stopSeeing", "Providers will stop seeing it.", "ผู้ให้บริการจะไม่เห็นคำขอนี้อีก"),
 ("c.req.lookingLeft", "Looking nearby · {{time}} left", "กำลังหาใกล้ ๆ · เหลือ {{time}}"), ("c.req.cancelled", "Cancelled", "ยกเลิกแล้ว"), ("c.req.ended", "This request has ended", "คำขอนี้สิ้นสุดแล้ว"),
 ("c.req.searching", "Searching within {{distance}}. The search widens while you wait.", "กำลังค้นหาในระยะ {{distance}} ระยะจะกว้างขึ้นเมื่อรอนานขึ้น"),
 ("c.req.offers", "Offers ({{n}})", "ข้อเสนอ ({{n}})"), ("c.req.waiting", "Waiting for providers to answer…", "กำลังรอผู้ให้บริการตอบ…"), ("c.req.noOffers", "No offers came in.", "ไม่มีข้อเสนอเข้ามา"),
 ("c.req.offerLine", "{{price}} · arrives in about {{minutes}} min", "{{price}} · ถึงใน {{minutes}} นาที"), ("c.req.away", " · {{distance}} away", " · ห่าง {{distance}}"),
 ("c.req.choosing", "Choosing…", "กำลังเลือก…"), ("c.req.choose", "Choose this provider", "เลือกผู้ให้บริการรายนี้"), ("c.req.backToLook", "Back to Look Around", "กลับไปหน้าดูรอบตัว"),
 # my requests
 ("c.reqs.request", "Request", "คำขอ"), ("c.reqs.notConnected", "Not connected to Supabase yet, so there are no requests to show. See readme.txt to connect.", "ยังไม่ได้เชื่อมต่อ Supabase จึงไม่มีคำขอให้แสดง ดู readme.txt เพื่อเชื่อมต่อ"),
 ("c.reqs.signInToSee", "Sign in to see your requests", "เข้าสู่ระบบเพื่อดูคำขอของคุณ"), ("c.reqs.empty", "You have not sent a request yet.", "คุณยังไม่ได้ส่งคำขอ"),
 # home
 ("c.home.title", "Look Around", "ดูรอบตัว"), ("c.home.beta", "Beta · {{source}}{{denied}} · {{n}} nearby", "เบต้า · {{source}}{{denied}} · ใกล้เคียง {{n}} ราย"),
 ("c.home.live", "live providers", "ผู้ให้บริการจริง"), ("c.home.sample", "sample providers", "ผู้ให้บริการตัวอย่าง"),
 ("c.home.locOff", " · location off, showing central Bangkok", " · ปิดตำแหน่ง แสดงใจกลางกรุงเทพฯ"),
 ("c.home.requestNow", "Request now", "ขอบริการทันที"), ("c.home.myOrders", "My orders", "คำสั่งของฉัน"),
 # titles
 ("c.title.order", "Order", "คำสั่ง"), ("c.title.chat", "Chat", "แชต"), ("c.title.request", "Request", "คำขอ"), ("c.title.myRequests", "My requests", "คำขอของฉัน"),
]:
    p.add(k, en, th)

# ---- orders/[id].tsx
f = A + "orders/[id].tsx"
p.replace_once(f, "import { colors, fontSizes, spacing } from '@lelelolo/tokens';", "import { useT } from '@lelelolo/i18n';\nimport { colors, fontSizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, "  const router = useRouter();\n  const apis = useApis();", "  const router = useRouter();\n  const t = useT();\n  const apis = useApis();")
p.replace_once(f, "{error ?? 'Loading…'}", "{error ?? t('common.loading')}")
p.replace_once(f, "confirmAction('Cancel this order?', 'This cannot be undone.', 'Cancel order')", "confirmAction(t('c.order.cancelTitle'), t('c.order.cannotUndo'), t('action.cancelOrder'))")
p.replace_once(f, '<Button label="Approve"', "<Button label={t('common.approve')}")
p.replace_once(f, '<Button label="Decline"', "<Button label={t('common.decline')}")
p.replace_once(f, ">Photos</Text>", ">{t('common.photos')}</Text>")
p.replace_once(f, '<Button label="Chat with the provider"', "<Button label={t('c.order.chat')}")
p.replace_once(f, '<Button label="Cancel order" variant="secondary"', "<Button label={t('action.cancelOrder')} variant=\"secondary\"")

# ---- order/[vendorId].tsx
f = A + "order/[vendorId].tsx"
p.replace_once(f, "import { colors, fontSizes, spacing } from '@lelelolo/tokens';", "import { useT } from '@lelelolo/i18n';\nimport { colors, fontSizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, "  const router = useRouter();\n  const { status } = useAuth();", "  const router = useRouter();\n  const t = useT();\n  const { status } = useAuth();")
p.replace_once(f, "setLoadError('Something went wrong. Please try again')", "setLoadError(t('err.generic'))")
p.replace_once(f, "  }, [apis, vendorId, nowMs]);", "  }, [apis, vendorId, nowMs, t]);")
p.replace_once(f, ">This is a sample provider, so it cannot take orders. Real providers appear once the app is connected to Supabase (see readme.txt).</Text>", ">{t('c.place.sample')}</Text>")
p.replace_once(f, ">Not connected to Supabase yet, so orders cannot be placed. See readme.txt to connect.</Text>", ">{t('c.place.unconfigured')}</Text>")
p.replace_once(f, ">Sign in to place an order.</Text><Button label=\"Sign in\"", ">{t('c.place.signInToOrder')}</Text><Button label={t('common.signIn')}")
p.replace_once(f, "title={`Order from ${info?.shopName ?? name ?? 'provider'}`}", "title={t('c.place.title', { name: info?.shopName ?? name ?? t('c.place.providerFallback') })}")
p.replace_once(f, "{offers === null && !loadError ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Loading…</Text> : null}", "{offers === null && !loadError ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('common.loading')}</Text> : null}")
p.replace_once(f, ">This provider has not listed any services yet.</Text>", ">{t('c.place.noServices')}</Text>")
p.replace_once(f, "heading('Choose services')", "heading(t('c.place.chooseServices'))")
p.replace_once(f, ">{formatBaht(o.priceMinor)} · {o.durationMinutes ?? 60} min</Text>", ">{t('c.place.priceDuration', { price: formatBaht(o.priceMinor), minutes: o.durationMinutes ?? 60 })}</Text>")
p.replace_once(f, "accessibilityLabel={`Quantity ${qty[o.id] ?? 0}`}", "accessibilityLabel={t('c.place.quantity', { n: qty[o.id] ?? 0 })}")
p.replace_once(f, "heading('When')", "heading(t('c.place.when'))")
p.replace_once(f, 'label="Book a time slot"', "label={t('c.place.bookSlot')}")
p.replace_once(f, ">This job takes about {durationMinutes} minutes</Text>", ">{t('c.place.takesAbout', { minutes: durationMinutes })}</Text>")
p.replace_once(f, ">No free times on this day. Try another day.</Text>", ">{t('c.place.noFreeTimes')}</Text>")
p.replace_once(f, ">No time is booked. Agree a time with the provider in chat.</Text>", ">{t('c.place.noTimeBooked')}</Text>")
p.replace_once(f, "heading('Payment')", "heading(t('c.place.payment'))")
p.replace_once(f, "heading('Location')", "heading(t('c.place.location'))")
p.replace_once(f, 'label="Share my location with this order"', "label={t('c.place.shareLocation')}")
p.replace_once(f, "{source === 'gps' ? 'The provider sees only your rough area until they accept.' : 'Location is off. You can agree an address in chat.'}", "{source === 'gps' ? t('c.place.roughArea') : t('c.place.locationOff')}")
p.replace_once(f, ">Total {formatBaht(total)}</Text>", ">{t('order.total', { amount: formatBaht(total) })}</Text>")
p.replace_once(f, ">The price is locked when you order. Extra charges need your approval.</Text>", ">{t('c.place.priceLocked')}</Text>")
p.replace_once(f, "label={placing ? 'Placing order…' : 'Place order'}", "label={placing ? t('c.place.placing') : t('c.place.placeOrder')}")

# ---- request/new.tsx
f = A + "request/new.tsx"
p.replace_once(f, "import { colors, fontSizes, spacing } from '@lelelolo/tokens';", "import { useT } from '@lelelolo/i18n';\nimport { colors, fontSizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, "  const router = useRouter();\n  const { status } = useAuth();", "  const router = useRouter();\n  const t = useT();\n  const { status } = useAuth();")
p.replace_once(f, ">Sign in to send a request.</Text><Button label=\"Sign in\"", ">{t('c.new.signInToSend')}</Text><Button label={t('common.signIn')}")
p.replace_once(f, "setError('Choose a service')", "setError(t('c.new.chooseService'))")
p.replace_once(f, "setError('Enter the budget in baht, for example 500')", "setError(t('c.new.budgetFormat'))")
p.replace_once(f, "setError('Turn on location so providers know which area you are in')", "setError(t('c.new.turnOnLocation'))")
p.replace_once(f, "        Nearby providers can answer for {REQUEST_EXPIRY_MINUTES} minutes. They only see the area you are in, not your exact spot, until you choose one.\n", "        {t('c.new.intro', { minutes: REQUEST_EXPIRY_MINUTES })}\n")
p.replace_once(f, ">What do you need?</Text>", ">{t('c.new.whatNeed')}</Text>")
p.replace_once(f, ">No service can be requested right now.</Text>", ">{t('c.new.noService')}</Text>")
p.replace_once(f, '<TextField label="Details" value={note} onChangeText={setNote} maxLength={500} placeholder="For example: the kitchen tap is leaking" />', "<TextField label={t('c.new.details')} value={note} onChangeText={setNote} maxLength={500} placeholder={t('c.new.detailsHint')} />")
p.replace_once(f, 'label="Budget in baht (optional)"', "label={t('c.new.budget')}")
p.replace_once(f, ">Pay with</Text>", ">{t('c.new.payWith')}</Text>")
p.replace_once(f, "label={busy ? 'Sending…' : 'Send request'}", "label={busy ? t('common.sending') : t('c.new.send')}")

# ---- request/[id].tsx
f = A + "request/[id].tsx"
p.replace_once(f, "import { colors, fontSizes, spacing } from '@lelelolo/tokens';", "import { useT } from '@lelelolo/i18n';\nimport { colors, fontSizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, "  const router = useRouter();\n  const { request, offers", "  const router = useRouter();\n  const t = useT();\n  const { request, offers")
p.replace_once(f, "{error ?? 'Loading…'}", "{error ?? t('common.loading')}")
p.replace_once(f, "confirmAction('Cancel this request?', 'Providers will stop seeing it.', 'Cancel request')", "confirmAction(t('c.req.cancelTitle'), t('c.req.stopSeeing'), t('common.cancelRequest'))")
p.replace_once(f, "{open ? `Looking nearby · ${formatCountdown(requestSecondsLeft(request.expiresAtMs, nowMs))} left` : request.status === 'cancelled' ? 'Cancelled' : 'This request has ended'}", "{open ? t('c.req.lookingLeft', { time: formatCountdown(requestSecondsLeft(request.expiresAtMs, nowMs)) }) : request.status === 'cancelled' ? t('c.req.cancelled') : t('c.req.ended')}")
p.replace_once(f, ">Searching within {formatDistance(requestRadiusMeters(request.createdAtMs, nowMs))}. The search widens while you wait.</Text>", ">{t('c.req.searching', { distance: formatDistance(requestRadiusMeters(request.createdAtMs, nowMs)) })}</Text>")
p.replace_once(f, ">Offers ({offers.length})</Text>", ">{t('c.req.offers', { n: offers.length })}</Text>")
p.replace_once(f, "{open ? 'Waiting for providers to answer…' : 'No offers came in.'}", "{open ? t('c.req.waiting') : t('c.req.noOffers')}")
p.replace_once(f, ">{formatBaht(o.priceMinor)} · arrives in about {o.etaMinutes} min{o.distanceM !== null ? ` · ${formatDistance(o.distanceM)} away` : ''}</Text>", ">{t('c.req.offerLine', { price: formatBaht(o.priceMinor), minutes: o.etaMinutes })}{o.distanceM !== null ? t('c.req.away', { distance: formatDistance(o.distanceM) }) : ''}</Text>")
p.replace_once(f, "label={busy ? 'Choosing…' : 'Choose this provider'}", "label={busy ? t('c.req.choosing') : t('c.req.choose')}")
p.replace_once(f, '<Button label="Cancel request" variant="secondary"', "<Button label={t('common.cancelRequest')} variant=\"secondary\"")
p.replace_once(f, '<Button label="Back to Look Around"', "<Button label={t('c.req.backToLook')}")

# ---- requests/index.tsx
f = A + "requests/index.tsx"
p.replace_once(f, "import { colors, fontSizes, spacing } from '@lelelolo/tokens';", "import { useT } from '@lelelolo/i18n';\nimport { colors, fontSizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, "  const router = useRouter();\n  const { status } = useAuth();", "  const router = useRouter();\n  const t = useT();\n  const { status } = useAuth();")
p.replace_once(f, "?.name ?? 'Request';", "?.name ?? t('c.reqs.request');")
p.replace_once(f, ">Not connected to Supabase yet, so there are no requests to show. See readme.txt to connect.</Text>", ">{t('c.reqs.notConnected')}</Text>")
p.replace_once(f, 'label="Sign in to see your requests"', "label={t('c.reqs.signInToSee')}")
p.replace_once(f, ">You have not sent a request yet.</Text>", ">{t('c.reqs.empty')}</Text>")
p.replace_once(f, '<Button label="Refresh"', "<Button label={t('common.refresh')}")

# ---- index.tsx (home)
f = A + "index.tsx"
p.replace_once(f, "import { colors, fontSizes, spacing } from '@lelelolo/tokens';", "import { useT } from '@lelelolo/i18n';\nimport { colors, fontSizes, spacing } from '@lelelolo/tokens';")
p.replace_once(f, "export default function LookAround() {\n", "export default function LookAround() {\n  const t = useT();\n")
p.replace_once(f, '<Screen title="Look Around">', "<Screen title={t('c.home.title')}>")
p.replace_once(f, "        Beta · {catalogSource === 'live' ? 'live providers' : 'sample providers'}{source === 'denied' ? ' · location off, showing central Bangkok' : ''} · {la.results.length} nearby\n",
  "        {t('c.home.beta', { source: catalogSource === 'live' ? t('c.home.live') : t('c.home.sample'), denied: source === 'denied' ? t('c.home.locOff') : '', n: la.results.length })}\n")
p.replace_once(f, '<Button label="Request now"', "<Button label={t('c.home.requestNow')}")
p.replace_once(f, "label={status === 'signed_in' ? 'My orders' : 'Sign in'}", "label={status === 'signed_in' ? t('c.home.myOrders') : t('common.signIn')}")

# ---- layout titles (a function so they follow the language)
f = A + "_layout.tsx"
p.replace_once(f, "import { I18nProvider } from '@lelelolo/i18n';", "import { I18nProvider, useT } from '@lelelolo/i18n';")
p.replace_once(f, "export default function RootLayout() {\n  return (\n    <I18nProvider storage={AsyncStorage}>\n    <AuthProvider>\n      <PushRegistration />\n      <StatusBar style=\"auto\" />\n      <Stack screenOptions={{ headerShown: true }}>\n",
  "/** The screen titles live inside the provider so they change with the language. */\nconst Screens = () => {\n  const t = useT();\n  return (\n      <Stack screenOptions={{ headerShown: true }}>\n")
p.replace_once(f, "options={{ headerShown: false, title: 'Look Around' }}", "options={{ headerShown: false, title: t('c.home.title') }}")
p.replace_once(f, "options={{ title: 'Sign in' }}", "options={{ title: t('common.signIn') }}")
p.replace_once(f, '<Stack.Screen name="order/[vendorId]" options={{ title: \'Order\' }} />', "<Stack.Screen name=\"order/[vendorId]\" options={{ title: t('c.title.order') }} />")
p.replace_once(f, "options={{ title: 'My orders' }}", "options={{ title: t('c.home.myOrders') }}")
p.replace_once(f, '<Stack.Screen name="orders/[id]" options={{ title: \'Order\' }} />', "<Stack.Screen name=\"orders/[id]\" options={{ title: t('c.title.order') }} />")
p.replace_once(f, "options={{ title: 'Chat' }}", "options={{ title: t('c.title.chat') }}")
p.replace_once(f, "options={{ title: 'Request now' }}", "options={{ title: t('c.home.requestNow') }}")
p.replace_once(f, '<Stack.Screen name="request/[id]" options={{ title: \'Request\' }} />', "<Stack.Screen name=\"request/[id]\" options={{ title: t('c.title.request') }} />")
p.replace_once(f, "options={{ title: 'My requests' }}", "options={{ title: t('c.title.myRequests') }}")
p.replace_once(f, "      </Stack>\n    </AuthProvider>\n    </I18nProvider>\n  );\n}\n",
  "      </Stack>\n  );\n};\n\nexport default function RootLayout() {\n  return (\n    <I18nProvider storage={AsyncStorage}>\n      <AuthProvider>\n        <PushRegistration />\n        <StatusBar style=\"auto\" />\n        <Screens />\n      </AuthProvider>\n    </I18nProvider>\n  );\n}\n")
p.finish()
