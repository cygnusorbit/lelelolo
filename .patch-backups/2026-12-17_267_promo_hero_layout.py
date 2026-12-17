"""Patch 267 (Promo hero layout, Grab IMG_5757/5758): a Hero promo with a picture shows the picture, then its title with a round chevron and its text line; the other promos sit in a sideways row of cards under it.
Follows PromoCarousel (AccountViews.tsx) and the SectionHeader round arrow (HomeViews.tsx); a Hero without a picture and a Home with no Hero keep today's carousels."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("267_promo_hero_layout")
A = "packages/ui/src/AccountViews.tsx"
p.replace_once(A, """                <Pressable key={p.id} accessibilityRole="button" accessibilityLabel={`${p.title}. ${p.body}`} onPress={() => onOpen(p)} style={({ pressed }) => ({ width, opacity: pressed ? 0.9 : 1 })}>
                  <Image accessibilityIgnoresInvertColors source={{ uri: picture }} resizeMode="cover" style={{ width, height: hero ? sizes.heroBanner : sizes.promoCard, borderRadius: radius.lg, backgroundColor: colors.primarySoft }} />
                </Pressable>""",
"""                <Pressable key={p.id} accessibilityRole="button" accessibilityLabel={`${p.title}. ${p.body}`} onPress={() => onOpen(p)} style={({ pressed }) => ({ width, gap: spacing.sm, opacity: pressed ? 0.9 : 1 })}>
                  <Image accessibilityIgnoresInvertColors source={{ uri: picture }} resizeMode="cover" style={{ width, height: hero ? sizes.heroBanner : sizes.promoCard, borderRadius: radius.lg, backgroundColor: colors.primarySoft }} />
                  {hero ? (
                    <>
                      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
                        <Text numberOfLines={2} style={{ ...nativeText.h1, flexShrink: 1 }}>{p.title}</Text>
                        <View style={{ width: sizes.buttonSmall, height: sizes.buttonSmall, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: 'center', justifyContent: 'center' }}>
                          <AppIcon name="chevron-forward" color={colors.text} />
                        </View>
                      </View>
                      {p.body !== '' ? <Text numberOfLines={2} style={{ ...nativeText.body }}>{p.body}</Text> : null}
                    </>
                  ) : null}
                </Pressable>""")
p.replace_once(A, "/** A small grey line with the app's version, at the bottom of Settings. */", """/** Promotions as a sideways row of cards (Grab: the cards under the hero). A card with a picture shows the picture; the others show the title and text on the brand colour. */
export const PromoRow = ({ promos, onOpen, pictureUrl }: { promos: readonly PromoView[]; onOpen: (p: PromoView) => void; pictureUrl?: (path: string) => string | null }) => {
  const t = useT();
  if (promos.length === 0) return null;
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.md }} accessibilityLabel={t('promo.carousel')}>
      {promos.map((p) => {
        const picture = p.picturePath && pictureUrl ? pictureUrl(p.picturePath) : null;
        return (
          <Pressable key={p.id} accessibilityRole="button" accessibilityLabel={`${p.title}. ${p.body}`} onPress={() => onOpen(p)} style={({ pressed }) => ({ width: sizes.railCard, opacity: pressed ? 0.9 : 1 })}>
            {picture ? (
              <Image accessibilityIgnoresInvertColors source={{ uri: picture }} resizeMode="cover" style={{ width: sizes.railCard, height: sizes.promoCard, borderRadius: radius.lg, backgroundColor: colors.primarySoft }} />
            ) : (
              <View style={{ width: sizes.railCard, minHeight: sizes.promoCard, padding: spacing.lg, borderRadius: radius.lg, backgroundColor: colors.primaryInk, gap: spacing.xs }}>
                <Text numberOfLines={2} style={{ ...nativeText.h2, color: colors.onPrimaryInk }}>{p.title}</Text>
                {p.body !== '' ? <Text numberOfLines={3} style={{ ...nativeText.body, color: colors.onPrimaryInk }}>{p.body}</Text> : null}
              </View>
            )}
          </Pressable>
        );
      })}
    </ScrollView>
  );
};

/** A small grey line with the app's version, at the bottom of Settings. */""")
W = "apps/customer/src/home/CustomerWidgets.tsx"
p.replace_once(W, "OrderListItem, PriceTag, ProgressCard, PromoCarousel,", "OrderListItem, PriceTag, ProgressCard, PromoCarousel, PromoRow,")
p.replace_once(W, "      <PromoCarousel promos={cards} onOpen={open} pictureUrl={pictureUrl} />\n", "      {heroes.length > 0 ? <PromoRow promos={cards} onOpen={open} pictureUrl={pictureUrl} /> : <PromoCarousel promos={cards} onOpen={open} pictureUrl={pictureUrl} />}\n")
p.apply()
