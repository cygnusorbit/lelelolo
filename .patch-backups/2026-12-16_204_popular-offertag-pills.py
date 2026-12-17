"""Most popular on the shop page, Offer tag on vendor cards, Profile pills on Account (migration 0058). Followed: shop page order/[vendorId].tsx, VendorCard, account.tsx, Grab IMG_5778, 5776, 5781."""
import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

R = Path(os.environ['LELELOLO_ROOT'])
p = Patch("204_popular-offertag-pills")
SF = "packages/supabase/src/shopfront.ts"
p.replace_once(SF, "    setFavourite: (vendorId: string, on: boolean, notify = false)", """    /** The ids of this shop's best-selling services (sold twice or more, at most 3). */
    async popularOffers(vendorId: string): Promise<ApiResult<string[]>> {
      const { data, error } = await client.rpc('popular_offers', { p_vendor: vendorId });
      if (error) return failed(error);
      const parsed = z.array(z.object({ offer_id: z.string().uuid() })).safeParse(data);
      return parsed.success ? ok(parsed.data.map((r) => r.offer_id)) : unexpected();
    },
    /** The ids of the shops with a coupon customers can use now (for the Offer tag). */
    async shopsWithOffers(): Promise<ApiResult<string[]>> {
      const { data, error } = await client.rpc('shops_with_offers');
      if (error) return failed(error);
      const parsed = z.array(z.object({ vendor_id: z.string().uuid() })).safeParse(data);
      return parsed.success ? ok(parsed.data.map((r) => r.vendor_id)) : unexpected();
    },
    setFavourite: (vendorId: string, on: boolean, notify = false)""", done_if="async popularOffers(")

p.create("apps/customer/src/state/useShopsWithOffers.ts", r"""import { useEffect, useState } from 'react';
import { useApis } from './session';

/** The shops with a usable coupon right now, for the Offer tag. Empty until loaded or when signed out. */
export const useShopsWithOffers = (): ReadonlySet<string> => {
  const apis = useApis();
  const [ids, setIds] = useState<ReadonlySet<string>>(new Set());
  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.shopFront.shopsWithOffers().then((r) => { if (alive && r.ok) setIds(new Set(r.data)); });
    return () => { alive = false; };
  }, [apis]);
  return ids;
};
""")
VC = "apps/customer/src/components/VendorCard.tsx"
p.replace_once(VC, "type Props = { vendor: SearchResult; categoryName: string; photoUrl?: string | null; onOrder: () => void; onChat: () => void };", "type Props = { vendor: SearchResult; categoryName: string; photoUrl?: string | null; tag?: string; onOrder: () => void; onChat: () => void };", done_if="photoUrl?: string | null; tag?: string")
p.replace_once(VC, "export const VendorCard = ({ vendor, categoryName, photoUrl, onOrder, onChat }: Props) => {", "export const VendorCard = ({ vendor, categoryName, photoUrl, tag, onOrder, onChat }: Props) => {", done_if="photoUrl, tag, onOrder")
p.replace_once(VC, "        <View style={{ flex: 1, gap: spacing.xs }}>\n          <Text style={{ ...nativeText.h2 }}><TranslatedText", "        <View style={{ flex: 1, gap: spacing.xs }}>\n          {tag ? <Text style={{ ...nativeText.label, color: colors.primaryInk }}>{tag}</Text> : null}\n          <Text style={{ ...nativeText.h2 }}><TranslatedText", done_if="{tag ? <Text")
VG = "apps/customer/src/components/VendorGrid.tsx"
p.replace_once(VG, "photoUrl?: (path: string) => string | null; onOrder", "photoUrl?: (path: string) => string | null; offerShops?: ReadonlySet<string>; onOrder", done_if="offerShops?: ReadonlySet")
p.replace_once(VG, "({ results, categories, photoUrl, onOrder, onChat }: Props)", "({ results, categories, photoUrl, offerShops, onOrder, onChat }: Props)", done_if="photoUrl, offerShops, onOrder")
p.replace_once(VG, "onOrder={() => onOrder(item.id)} onChat={() => onChat(item.id)} />", "tag={offerShops?.has(item.id) ? translate('v.offerTag') : undefined} onOrder={() => onOrder(item.id)} onChat={() => onChat(item.id)} />", done_if="translate('v.offerTag')")
L = "apps/customer/app/look-around.tsx"
p.replace_once(L, "import { useSearchCenter } from '../src/state/useSearchCenter';", "import { useSearchCenter } from '../src/state/useSearchCenter';\nimport { useShopsWithOffers } from '../src/state/useShopsWithOffers';", done_if="useShopsWithOffers }")
p.replace_once(L, "  const [scope, setScope] = useState<MapScope>('all');\n", "  const [scope, setScope] = useState<MapScope>('all');\n  const offerShops = useShopsWithOffers();\n", done_if="const offerShops = useShopsWithOffers();")
p.replace_once(L, "photoUrl={photoUrl} onOrder={goOrder}", "photoUrl={photoUrl} offerShops={offerShops} onOrder={goOrder}", done_if="offerShops={offerShops}")
p.replace_once(L, "photoUrl={selected.photoPath ? photoUrl(selected.photoPath) : null} onOrder", "photoUrl={selected.photoPath ? photoUrl(selected.photoPath) : null} tag={offerShops.has(selected.id) ? t('v.offerTag') : undefined} onOrder", done_if="tag={offerShops.has(selected.id)")

S = "apps/customer/app/order/[vendorId].tsx"
p.replace_once(S, "  const [optionsOpen, setOptionsOpen] = useState(false);\n", "  const [optionsOpen, setOptionsOpen] = useState(false);\n  const [popular, setPopular] = useState<ReadonlySet<string>>(new Set());\n", done_if="setPopular] = useState")
p.replace_once(S, "      if (s.ok) setSections(s.data);\n", "      if (s.ok) setSections(s.data);\n      void apis.shopFront.popularOffers(vendorId).then((r) => { if (alive && r.ok) setPopular(new Set(r.data)); });\n", done_if="setPopular(new Set(r.data))")
p.replace_once(S, "          <TranslatedText style={{ ...nativeText.h2 }} text={o.title} />\n", "          {popular.has(o.id) ? <Text style={{ ...nativeText.label, color: colors.primaryInk }}>{t('shop.mostPopular')}</Text> : null}\n          <TranslatedText style={{ ...nativeText.h2 }} text={o.title} />\n", done_if="t('shop.mostPopular')")

A = "apps/customer/app/(tabs)/account.tsx"
p.replace_once(A, "import { BetaNote, BrandBadge, EmptyState, MenuGroup, MenuRow, ProfileHeader,", "import { BetaNote, BrandBadge, EmptyState, MenuGroup, MenuRow, PillButton, ProfileHeader,", done_if="MenuRow, PillButton, ProfileHeader")
p.replace_once(A, "  const [coins, setCoins] = useState<number | null>(null);\n", "  const [coins, setCoins] = useState<number | null>(null);\n  const [level, setLevel] = useState<number | null>(null);\n", done_if="setLevel] = useState")
p.replace_once(A, "if (alive && r.ok) setCoins(r.data.coins); });", "if (alive && r.ok) { setCoins(r.data.coins); setLevel(r.data.level); } });", done_if="setLevel(r.data.level)")
p.replace_once(A, "      <BrandBadge brand={brand} />\n", "      {coins !== null && level !== null ? (\n        <View style={{ flexDirection: 'row', gap: spacing.sm, flexWrap: 'wrap' }}>\n          <PillButton icon=\"gift-outline\" label={t('rewards.coins', { n: coins })} onPress={() => router.push('/rewards')} />\n          <PillButton icon=\"star-outline\" label={t('rewards.level', { n: level })} onPress={() => router.push('/rewards')} />\n        </View>\n      ) : null}\n      <BrandBadge brand={brand} />\n", done_if="t('rewards.level', { n: level })")
p.replace_once(A, "import { useCallback, useState } from 'react';", "import { useCallback, useState } from 'react';\nimport { View } from 'react-native';\nimport { spacing } from '@lelelolo/tokens';", done_if="import { spacing } from '@lelelolo/tokens';")
p.replace_once("packages/i18n/src/messages/en.ts", "  'shop.share': 'Share',\n", "  'shop.share': 'Share',\n  'shop.mostPopular': 'Most popular',\n  'v.offerTag': 'Offer',\n", done_if="'shop.mostPopular'")
p.replace_once("packages/i18n/src/messages/th.ts", "  'shop.share': ", "  'shop.mostPopular': 'ยอดนิยม',\n  'v.offerTag': 'ข้อเสนอ',\n  'shop.share': ", done_if="'shop.mostPopular'")
# docs
MP = "docs/MASTER_PLAN.md"
src = (R / MP).read_text(encoding="utf-8")
line = next(l for l in src.splitlines() if l.startswith("| **Notices**, **Franchise notices** |"))
p.replace_once(MP, line, line + "\n| **Offer** (tag), **Most popular** (tag) | Customer app: the small tag on a vendor card when the vendor has a coupon customers can use now; the tag on a service a shop sells most (sold twice or more, top three) | Interface rule (Layout follows Grab, IMG_5776 and 5778); named 2026-12-16 after the user's \"Go all\"; built in migration 0058 |", done_if="| **Offer** (tag)")
p.replace_once(MP, "Not built: offer tags, the Most popular two-column items, and the route map on the order page.", "Vendor cards carry an Offer tag when the vendor has a usable coupon, and a shop's best sellers carry a Most popular tag (migration 0058). Not built: the Most popular two-column picture cards (services have no pictures yet) and the route map on the order page (orders keep only a rounded location, and only if the customer shares it).", done_if="Vendor cards carry an Offer tag")
p.replace_once(MP, "Not built: the Profile and level pills, big pictures on Favourites, saved payment cards (Release 2).", "Account shows Coins and Level pills under the profile card. Not built: big pictures on Favourites, saved payment cards (Release 2).", done_if="Account shows Coins and Level pills")
tc = (R / "docs/TEST_CHECKLIST.md").read_text(encoding="utf-8")
last = next(l for l in tc.splitlines() if l.startswith("65. [ ]"))
p.replace_once("docs/TEST_CHECKLIST.md", last, last + "\n66. [ ] A vendor with an active coupon shows an Offer tag on its card in Look Around (list and map); with the coupon switched off or expired the tag is gone.\n67. [ ] On a shop page, a service sold at least twice (not cancelled) shows Most popular.\n68. [ ] Account shows Coins and Level pills under the profile; both open Rewards.", done_if="66. [ ] A vendor with an active coupon")
st = "docs/STATUS.md"
p.replace_once(st, "- Not done: camera", "- Added after \"Go all\" (patch 204, migration 0058, applied to TEST): Offer tag on vendor cards, Most popular tag on a shop's best sellers, Coins and Level pills on Account. Not built: Most popular picture cards (services have no pictures), route map on the order page (rounded, optional location only), big pictures on Favourites.\n- Not done: camera", done_if="Added after \"Go all\"") if False else None
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Grab parity, Offer and Most popular tags (migration 0058): vendor cards show an Offer tag when the shop has a coupon you can use, a shop's best sellers show Most popular, and Account shows Coins and Level buttons under your profile\n", done_if="Offer and Most popular tags")
p.apply()
