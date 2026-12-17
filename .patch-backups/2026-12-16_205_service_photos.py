"""Patch 205: a photo for each service (offers.photo_path, migration 0059).
Vendor Catalog adds/changes it, shop page shows it, Most popular picture cards, Favourites shop pictures."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch

p = Patch("205_service_photos")

# --- types
p.replace_once("packages/types/src/shopfront.ts",
  "section_id: z.string().uuid().nullable().optional(), stock: z.number().int().nullable().optional(), available: z.boolean().optional(),\n});",
  "section_id: z.string().uuid().nullable().optional(), stock: z.number().int().nullable().optional(), available: z.boolean().optional(),\n  photo_path: z.string().nullable().optional(),\n});")
p.replace_once("packages/types/src/shopfront.ts",
  "stock: number | null; available: boolean; soldOut: boolean };",
  "stock: number | null; available: boolean; soldOut: boolean; photoPath: string | null };")
p.replace_once("packages/types/src/shopfront.ts",
  "stock, available, soldOut: isSoldOut(available, stock) };",
  "stock, available, soldOut: isSoldOut(available, stock), photoPath: r.photo_path ?? null };")

# --- supabase shopfront api
p.replace_once("packages/supabase/src/shopfront.ts",
  "const OFFER_COLUMNS = 'id, title, price_minor, duration_minutes, section_id, stock, available';",
  "const OFFER_COLUMNS = 'id, title, price_minor, duration_minutes, section_id, stock, available, photo_path';")
p.replace_once("packages/supabase/src/shopfront.ts",
  "    clearImage: (kind: ShopImageKind): Promise<ApiResult<null>> =>",
  """    /** Uploads a picture for one service into the vendor's own folder and records it on that service. Resolves to the stored path. */
    async uploadOfferPhoto(userId: string, offerId: string, uri: string): Promise<ApiResult<string>> {
      let bytes: ArrayBuffer;
      try { bytes = await readFile(uri); } catch { return { ok: false, message: translate('photo.readFailedPick') }; }
      if (bytes.byteLength === 0) return { ok: false, message: translate('photo.empty') };
      if (bytes.byteLength > MAX_PHOTO_BYTES) return { ok: false, message: translate('photo.tooLarge') };
      const path = `${userId}/offer-${offerId.slice(0, 8)}-${Date.now()}.jpg`;
      const up = await client.storage.from(SHOP_IMAGE_BUCKET).upload(path, bytes, { contentType: 'image/jpeg', upsert: true });
      if (up.error) return { ok: false, message: translate('photo.uploadFailed') };
      const { error } = await client.rpc('set_offer_photo', { p_offer: offerId, p_path: path });
      return error ? failed(error) : ok(path);
    },
    clearOfferPhoto: (offerId: string): Promise<ApiResult<null>> => call('set_offer_photo', { p_offer: offerId, p_path: null }),
    clearImage: (kind: ShopImageKind): Promise<ApiResult<null>> =>""")

# --- vendor-core + vendor load
p.replace_once("packages/vendor-core/src/shop.ts",
  "  active: z.boolean().default(true),\n});\nexport type OfferDraft",
  "  active: z.boolean().default(true),\n  /** Picture of the service (set with set_offer_photo, never sent by save_vendor_shop). */\n  photoPath: z.string().nullable().optional(),\n});\nexport type OfferDraft")
p.replace_once("packages/supabase/src/shop.ts",
  "service_location: ServiceLocationSchema, payment_methods: z.array(PaymentMethodSchema), active: z.boolean(),\n});",
  "service_location: ServiceLocationSchema, payment_methods: z.array(PaymentMethodSchema), active: z.boolean(), photo_path: z.string().nullable().optional(),\n});")
p.replace_once("packages/supabase/src/shop.ts",
  "service_location, payment_methods, active').eq('vendor_id', userId)",
  "service_location, payment_methods, active, photo_path').eq('vendor_id', userId)")
p.replace_once("packages/supabase/src/shop.ts",
  "serviceLocation: x.service_location, paymentMethods: x.payment_methods, active: x.active,\n      })),",
  "serviceLocation: x.service_location, paymentMethods: x.payment_methods, active: x.active, photoPath: x.photo_path ?? null,\n      })),")

# --- vendor catalog screen
V = "apps/vendor/app/catalog.tsx"
p.replace_once(V, "import { Text, View } from 'react-native';", "import { Image, Text, View } from 'react-native';\nimport * as ImagePicker from 'expo-image-picker';")
p.replace_once(V, "import { useVendor } from '../src/state/VendorProvider';", "import { useApis, useAuth } from '../src/state/AuthProvider';\nimport { useVendor } from '../src/state/VendorProvider';")
p.replace_once(V, "  const enabledPayments = useEnabledPaymentMethods();\n",
"""  const enabledPayments = useEnabledPaymentMethods();
  const apis = useApis();
  const { userId } = useAuth();
  const [photoOverride, setPhotoOverride] = useState<Readonly<Record<string, string | null>>>({});
  const [photoError, setPhotoError] = useState<string | null>(null);
  const photoOf = (id: string | undefined, saved: string | null | undefined): string | null => (id && id in photoOverride ? photoOverride[id] ?? null : saved ?? null);

  const changePhoto = async (offerId: string) => {
    if (!apis || !userId) return;
    setPhotoError(null);
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) { setPhotoError(t('vp.allowPhotos')); return; }
    const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], allowsEditing: true, aspect: [4, 3], quality: 0.7 });
    const uri = res.assets?.[0]?.uri;
    if (res.canceled || !uri) return;
    const r = await apis.shopFront.uploadOfferPhoto(userId, offerId, uri);
    if (r.ok) setPhotoOverride((m) => ({ ...m, [offerId]: r.data })); else setPhotoError(r.message);
  };
  const removePhoto = async (offerId: string) => {
    if (!apis) return;
    setPhotoError(null);
    const r = await apis.shopFront.clearOfferPhoto(offerId);
    if (r.ok) setPhotoOverride((m) => ({ ...m, [offerId]: null })); else setPhotoError(r.message);
  };
""")
p.replace_once(V,
"          <Text style={{ ...nativeText.h2 }}>{o.title}</Text>\n          <Text style={{ ...nativeText.bodyMuted }}>{o.priceIsFrom",
"""          {apis && photoOf(o.id, o.photoPath) ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.shopFront.imageUrl(photoOf(o.id, o.photoPath) ?? '') }} style={{ width: '100%', aspectRatio: 4 / 3, borderRadius: radius.md, backgroundColor: colors.border }} /> : null}
          <Text style={{ ...nativeText.h2 }}>{o.title}</Text>
          <Text style={{ ...nativeText.bodyMuted }}>{o.priceIsFrom""")
p.replace_once(V,
"          <Button label={t('vc.remove')} variant=\"secondary\"",
"""          {o.id ? (
            <>
              <Button label={photoOf(o.id, o.photoPath) ? t('vc.photo.change') : t('vc.photo.add')} variant="secondary" onPress={() => { void changePhoto(o.id ?? ''); }} />
              {photoOf(o.id, o.photoPath) ? <Button label={t('vc.photo.remove')} variant="secondary" onPress={() => { void removePhoto(o.id ?? ''); }} /> : null}
            </>
          ) : <Text style={{ ...nativeText.caption }}>{t('vc.photo.saveFirst')}</Text>}
          <Button label={t('vc.remove')} variant="secondary\"""")
p.replace_once(V, "    <Screen scroll>\n      {state.offers.map(", "    <Screen scroll>\n      {photoError ? <Text accessibilityLiveRegion=\"polite\" style={{ ...nativeText.error }}>{photoError}</Text> : null}\n      {state.offers.map(")

# --- ui picture card
H = "packages/ui/src/HomeViews.tsx"
p.replace_once(H, "import { AppIcon, type IconName } from './AppIcon';", "import { Image } from 'react-native';\nimport { AppIcon, type IconName } from './AppIcon';")
p.replace_once(H, "export const ThreadRow =",
"""/** A picture card (Grab "Most popular" / Favourites): picture on top, title and a muted line under it. Two fit side by side. */
export const PictureCard = ({ uri, title, line, tag, onPress }: { uri: string | null; title: string; line?: string; tag?: string; onPress?: () => void }) => (
  <Pressable accessibilityRole="button" accessibilityLabel={title} onPress={onPress} disabled={!onPress} style={{ flex: 1, minWidth: sizes.railCard / 2, gap: spacing.xs }}>
    {uri ? (
      <Image accessibilityIgnoresInvertColors source={{ uri }} style={{ width: '100%', aspectRatio: 4 / 3, borderRadius: radius.md, backgroundColor: colors.border }} />
    ) : (
      <View style={{ width: '100%', aspectRatio: 4 / 3, borderRadius: radius.md, backgroundColor: colors.primarySoft }} />
    )}
    {tag ? <Text style={{ ...nativeText.label, color: colors.primaryInk }}>{tag}</Text> : null}
    <Text numberOfLines={2} style={{ ...nativeText.h3 }}>{title}</Text>
    {line ? <Text numberOfLines={1} style={{ ...nativeText.bodyMuted }}>{line}</Text> : null}
  </Pressable>
);

export const ThreadRow =""")

# --- customer shop page
S = "apps/customer/app/order/[vendorId].tsx"
p.replace_once(S, "import { BottomSheet, Button, Card, Chip, Screen,", "import { BottomSheet, Button, Card, Chip, PictureCard, Screen,")
p.replace_once(S,
"      {offers && offers.length > 0 ? heading(t('c.place.chooseServices')) : null}\n      {shown.map((o, i) => (\n        <Card key={o.id}>",
"""      {apis && popularCards.length > 0 ? (
        <>
          {heading(t('shop.mostPopular'))}
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md }}>
            {popularCards.map((o) => (
              <PictureCard key={o.id} uri={o.photoPath ? apis.shopFront.imageUrl(o.photoPath) : null} title={o.title} line={t('c.place.priceDuration', { price: formatBaht(o.priceMinor), minutes: o.durationMinutes ?? 60 })} tag={t('shop.mostPopular')} onPress={o.soldOut ? undefined : () => setQuantity(o.id, (qty[o.id] ?? 0) + 1)} />
            ))}
          </View>
        </>
      ) : null}

      {offers && offers.length > 0 ? heading(t('c.place.chooseServices')) : null}
      {shown.map((o, i) => (
        <Card key={o.id}>
          {apis && o.photoPath ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.shopFront.imageUrl(o.photoPath) }} style={{ width: '100%', aspectRatio: 4 / 3, borderRadius: radius.md, backgroundColor: colors.border }} /> : null}""")
p.replace_once(S, "  const [popular, setPopular] = useState<ReadonlySet<string>>(new Set());",
"  const [popular, setPopular] = useState<ReadonlySet<string>>(new Set());\n  /** Picture cards only for popular services that have a picture; without pictures the plain tag on the list is enough. */\n  const popularCards = useMemo(() => (offers ?? []).filter((o) => popular.has(o.id) && o.photoPath !== null).slice(0, 4), [offers, popular]);")

# --- favourites
F = "apps/customer/app/favourites.tsx"
p.replace_once(F, "import { EmptyState, MenuGroup, MenuRow, Screen, SectionHeader } from '@lelelolo/ui';", "import { EmptyState, PictureCard, Screen, SectionHeader } from '@lelelolo/ui';")
p.replace_once(F,
"""            <MenuGroup>
              {g.rows.map((f) => (
                <MenuRow
                  key={f.vendorId}
                  icon={categoryIcon(category)}
                  label={f.shop.name}
                  detail={f.alerts.online || f.alerts.offer || f.alerts.coupon ? t('fav.notifyOn') : undefined}
                  onPress={() => router.push({ pathname: '/order/[vendorId]', params: { vendorId: f.vendorId, name: f.shop.name } })}
                />
              ))}
            </MenuGroup>""",
"""            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md }}>
              {g.rows.map((f) => (
                <PictureCard
                  key={f.vendorId}
                  uri={f.shop.photoPath && apis ? apis.shop.publicPhotoUrl(f.shop.photoPath) : null}
                  title={f.shop.name}
                  line={f.alerts.online || f.alerts.offer || f.alerts.coupon ? t('fav.notifyOn') : category}
                  onPress={() => router.push({ pathname: '/order/[vendorId]', params: { vendorId: f.vendorId, name: f.shop.name } })}
                />
              ))}
            </View>""")
p.replace_once(F, "import { categoryIcon } from '../src/home/categoryIcon';\n", "")

# --- i18n
for lang, rows in (("en", ["'vc.photo.add': 'Add photo'", "'vc.photo.change': 'Change photo'", "'vc.photo.remove': 'Remove photo'", "'vc.photo.saveFirst': 'Save your shop first, then you can add a photo to this service'"]),
                   ("th", ["'vc.photo.add': 'เพิ่มรูป'", "'vc.photo.change': 'เปลี่ยนรูป'", "'vc.photo.remove': 'ลบรูป'", "'vc.photo.saveFirst': 'บันทึกร้านก่อน แล้วจึงเพิ่มรูปให้บริการนี้ได้'"])):
    anchor = "  'vc.add': 'Add'," if lang == "en" else "  'vc.add': 'เพิ่ม',"
    p.replace_once(f"packages/i18n/src/messages/{lang}.ts", anchor, anchor + "\n" + "\n".join("  " + r + "," for r in rows))

p.apply()
