"""Patch 265 (Service badge, phase 2): the badge on service tiles (Home). Follows CountBadge / ServiceTile in packages/ui/src/HomeViews.tsx and the offerPercents call in packages/supabase/src/shopfront.ts (migration 0075)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("265_service_badge_app")

p.replace_once("packages/types/src/shopfront.ts", "export const OfferPercentRowSchema = z.object({ vendor_id: z.string().uuid(), percent: z.number().int().nullable() });",
"export const OfferPercentRowSchema = z.object({ vendor_id: z.string().uuid(), percent: z.number().int().nullable() });\nexport const CategoryPercentRowSchema = z.object({ category_id: z.string().uuid(), percent: z.number().int().nullable() });")
F = "packages/supabase/src/shopfront.ts"
p.replace_once(F, "OfferCardRowSchema, OfferPercentRowSchema,", "CategoryPercentRowSchema, OfferCardRowSchema, OfferPercentRowSchema,")
p.replace_once(F, "    setFavourite: (vendorId: string, on: boolean, notify = false)", r"""    /** The biggest live discount percent per service (category), for the Service badge on Home. */
    async categoryPercents(): Promise<ApiResult<Record<string, number>>> {
      const { data, error } = await client.rpc('category_offer_percents');
      if (error) return failed(error);
      const parsed = z.array(CategoryPercentRowSchema).safeParse(data);
      if (!parsed.success) return unexpected();
      return ok(Object.fromEntries(parsed.data.filter((r) => r.percent !== null).map((r) => [r.category_id, r.percent as number])));
    },
    setFavourite: (vendorId: string, on: boolean, notify = false)""")

U = "packages/ui/src/HomeViews.tsx"
p.replace_once(U, "export const ServiceTile = ({ icon, label, onPress, width, imageUrl }: { icon: IconName; label: string; onPress: () => void; width?: number; imageUrl?: string | null }) => (",
"export const ServiceTile = ({ icon, label, onPress, width, imageUrl, badge }: { icon: IconName; label: string; onPress: () => void; width?: number; imageUrl?: string | null; badge?: string }) => (")
p.replace_once(U, "      {imageUrl ? <Image accessibilityIgnoresInvertColors source={{ uri: imageUrl }} style={{ width: sizes.serviceIcon, height: sizes.serviceIcon }} resizeMode=\"contain\" /> : <AppIcon name={icon} size={sizes.serviceIcon} color={colors.primaryInk} />}\n    </View>",
"""      {imageUrl ? <Image accessibilityIgnoresInvertColors source={{ uri: imageUrl }} style={{ width: sizes.serviceIcon, height: sizes.serviceIcon }} resizeMode="contain" /> : <AppIcon name={icon} size={sizes.serviceIcon} color={colors.primaryInk} />}
      {badge ? (
        <View style={{ position: 'absolute', top: 0, right: -spacing.sm, paddingHorizontal: spacing.xs, borderRadius: radius.sm, backgroundColor: colors.primaryInk }}>
          <Text numberOfLines={1} style={{ ...nativeText.label, color: colors.onPrimaryInk }}>{badge}</Text>
        </View>
      ) : null}
    </View>""")

W = "apps/customer/src/home/CustomerWidgets.tsx"
p.replace_once(W, "const Services = ({ data }: { data: HomeData }) => {\n  const t = useT();\n  const router = useRouter();\n",
"""const Services = ({ data }: { data: HomeData }) => {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const [percents, setPercents] = useState<Record<string, number>>({});
  // Service badge: the biggest live discount in that service, in the Customer's Country (nothing is drawn when there is none).
  useFocusEffect(useCallback(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.shopFront.categoryPercents().then((r) => { if (alive && r.ok) setPercents(r.data); });
    return () => { alive = false; };
  }, [apis]));
""")
p.replace_once(W, "label={c.name} onPress={() => router.push({ pathname: '/look-around', params: { category: c.id } })} />", "label={c.name} badge={percents[c.id] ? t('price.off', { n: percents[c.id] }) : undefined} onPress={() => router.push({ pathname: '/look-around', params: { category: c.id } })} />")
p.apply()
