"""Phase 29A, customer app Home follows Grab (IMG_5757): header row (Scan, search, Rewards, Account), flat edge, 5-column x 2-row service grid that swipes with page dots,
no tile background, 14 regular labels, two Shortcut cards (Request now, Look Around), and a round chevron button beside section titles.
Followed: MASTER_PLAN Interface rule ("Layout and navigation follow Grab ... a home screen made of widgets"), Names: Scan, Rewards, Account, Request now, Look Around, Shortcut cards, Header buttons.
The vendor home keeps its greeting and rounded sheet (HomeHeader greeting and HomeSheet flat are optional)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("182_home-header-grid")
H = "packages/ui/src/HomeViews.tsx"

# tokens: one new size
p.replace_once("packages/tokens/src/index.ts", "tile: 56, tileIcon: 26, railCard", "tile: 56, tileIcon: 26, serviceIcon: 40, railCard", done_if="serviceIcon: 40")

# HomeViews imports
p.replace_once(H, "import { Children, Fragment, type ReactNode } from 'react';\nimport { Pressable, Text, View } from 'react-native';",
               "import { Children, Fragment, useState, type ReactNode } from 'react';\nimport { Pressable, ScrollView, Text, View } from 'react-native';", done_if="useState, type ReactNode")
p.replace_once(H, "import { Card } from './Card';", "import { Card, cardBoxStyle } from './Card';", done_if="Card, cardBoxStyle")

# HomeHeader: greeting optional
p.replace_once(H, """/** The coloured top of a home screen. It clears the status bar itself (home screens have no native header). */
export const HomeHeader = ({ greeting, children }: { greeting: string; children?: ReactNode }) => {
  const insets = useSafeAreaInsets();
  return (
    <View style={{ backgroundColor: colors.primary, paddingTop: insets.top + spacing.lg, paddingHorizontal: spacing.lg, paddingBottom: spacing.xxl + spacing.lg, gap: spacing.md }}>
      <Text accessibilityRole="header" numberOfLines={2} style={{ ...nativeText.h1, color: colors.primaryText }}>{greeting}</Text>
      {children}""",
"""/** The coloured top of a home screen. It clears the status bar itself (home screens have no native header). Without a greeting it is the slim Grab header that only holds `children`. */
export const HomeHeader = ({ greeting, children }: { greeting?: string; children?: ReactNode }) => {
  const insets = useSafeAreaInsets();
  return (
    <View style={{ backgroundColor: colors.primary, paddingTop: insets.top + spacing.lg, paddingHorizontal: spacing.lg, paddingBottom: greeting ? spacing.xxl + spacing.lg : spacing.lg, gap: spacing.md }}>
      {greeting ? <Text accessibilityRole="header" numberOfLines={2} style={{ ...nativeText.h1, color: colors.primaryText }}>{greeting}</Text> : null}
      {children}""", done_if="greeting?: string")

# HomeSheet: flat option
p.replace_once(H, """/** The white sheet that overlaps the bottom of HomeHeader and holds the widgets. */
export const HomeSheet = ({ children }: { children: ReactNode }) => (
  <View style={{ marginTop: -spacing.xl, backgroundColor: colors.background, borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, paddingTop: spacing.xl, paddingHorizontal: spacing.lg, paddingBottom: spacing.xxl, gap: spacing.xl }}>
    {children}
  </View>
);""",
"""/** The white area under HomeHeader that holds the widgets. By default it overlaps the header with rounded top corners; `flat` starts straight under the header, like Grab's home. */
export const HomeSheet = ({ children, flat = false }: { children: ReactNode; flat?: boolean }) => (
  <View style={flat
    ? { backgroundColor: colors.background, paddingTop: spacing.lg, paddingHorizontal: spacing.lg, paddingBottom: spacing.xxl, gap: spacing.xl }
    : { marginTop: -spacing.xl, backgroundColor: colors.background, borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, paddingTop: spacing.xl, paddingHorizontal: spacing.lg, paddingBottom: spacing.xxl, gap: spacing.xl }}>
    {children}
  </View>
);""", done_if="flat = false")

# HeaderButton after SearchBar, SectionHeader chevron
p.replace_once(H, """/** A section title with an optional "See all" style link on the right. */
export const SectionHeader = ({ title, actionLabel, onAction }: { title: string; actionLabel?: string; onAction?: () => void }) => (
  <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: spacing.md }}>
    <Text accessibilityRole="header" style={{ ...nativeText.h2, flexShrink: 1 }}>{title}</Text>
    {actionLabel && onAction ? (
      <Pressable accessibilityRole="link" accessibilityLabel={actionLabel} onPress={onAction} hitSlop={spacing.md} style={{ minHeight: minHitArea, justifyContent: 'center' }}>
        <Text style={{ ...nativeText.h3, color: colors.primaryInk }}>{actionLabel}</Text>
      </Pressable>
    ) : null}
  </View>
);""",
"""/** A round button for the home header (Scan, Rewards, Account). The picture is decorative; the label is what a screen reader says. */
export const HeaderButton = ({ icon, label, onPress }: { icon: IconName; label: string; onPress: () => void }) => (
  <Pressable
    accessibilityRole="button"
    accessibilityLabel={label}
    onPress={onPress}
    hitSlop={spacing.xs}
    style={({ pressed }) => ({ width: sizes.searchBar, height: sizes.searchBar, borderRadius: radius.pill, backgroundColor: colors.background, alignItems: 'center', justifyContent: 'center', opacity: pressed ? 0.9 : 1 })}
  >
    <AppIcon name={icon} color={colors.primaryInk} />
  </Pressable>
);

/** A section title. With an action it gets Grab's small round arrow button right after the title (the label is read aloud, not shown). */
export const SectionHeader = ({ title, actionLabel, onAction }: { title: string; actionLabel?: string; onAction?: () => void }) => (
  <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
    <Text accessibilityRole="header" style={{ ...nativeText.h2, flexShrink: 1 }}>{title}</Text>
    {actionLabel && onAction ? (
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={actionLabel}
        onPress={onAction}
        hitSlop={spacing.sm}
        style={({ pressed }) => ({ width: sizes.buttonSmall, height: sizes.buttonSmall, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: 'center', justifyContent: 'center', opacity: pressed ? 0.7 : 1 })}
      >
        <AppIcon name="chevron-forward" color={colors.text} />
      </Pressable>
    ) : null}
  </View>
);""", done_if="export const HeaderButton")

# ServiceTile + TileGrid
p.replace_once(H, """/** One round service icon with its name underneath; four fit in a row. */
export const ServiceTile = ({ icon, label, onPress }: { icon: IconName; label: string; onPress: () => void }) => (
  <Pressable accessibilityRole="button" accessibilityLabel={label} onPress={onPress} style={({ pressed }) => ({ width: '25%', alignItems: 'center', gap: spacing.xs, opacity: pressed ? 0.7 : 1 })}>
    <View style={{ width: sizes.tile, height: sizes.tile, borderRadius: radius.lg, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
      <AppIcon name={icon} size={sizes.tileIcon} color={colors.primaryInk} />
    </View>
    <Text numberOfLines={3} style={{ ...nativeText.caption, color: colors.text, alignSelf: 'stretch', textAlign: 'center' }}>{label}</Text>
  </Pressable>
);

export const TileGrid = ({ children }: { children: ReactNode }) => (
  <View style={{ flexDirection: 'row', flexWrap: 'wrap', rowGap: spacing.lg }}>{children}</View>
);""",
"""/** One service: a big icon with no box and its name in 14 regular underneath, like Grab. Five fit in a row (TileGrid). */
export const ServiceTile = ({ icon, label, onPress }: { icon: IconName; label: string; onPress: () => void }) => (
  <Pressable accessibilityRole="button" accessibilityLabel={label} onPress={onPress} style={({ pressed }) => ({ width: `${100 / TILES_PER_ROW}%`, alignItems: 'center', gap: spacing.xs, opacity: pressed ? 0.7 : 1 })}>
    <View style={{ width: sizes.tile, height: sizes.tile, alignItems: 'center', justifyContent: 'center' }}>
      <AppIcon name={icon} size={sizes.serviceIcon} color={colors.primaryInk} />
    </View>
    <Text numberOfLines={3} style={{ ...nativeText.body, alignSelf: 'stretch', textAlign: 'center' }}>{label}</Text>
  </Pressable>
);

const TILES_PER_ROW = 5;
const TILE_ROWS = 2;

/** The service grid: two rows of five that swipe sideways page by page, with a dot for each page (Grab). One page shows no dots. */
export const TileGrid = ({ children }: { children: ReactNode }) => {
  const tiles = Children.toArray(children);
  const perPage = TILES_PER_ROW * TILE_ROWS;
  const pageCount = Math.max(1, Math.ceil(tiles.length / perPage));
  const [width, setWidth] = useState(0);
  const [page, setPage] = useState(0);
  return (
    <View onLayout={(e) => setWidth(e.nativeEvent.layout.width)} style={{ gap: spacing.sm }}>
      {width > 0 ? (
        <ScrollView
          horizontal
          pagingEnabled
          scrollEnabled={pageCount > 1}
          showsHorizontalScrollIndicator={false}
          onMomentumScrollEnd={(e) => setPage(Math.min(pageCount - 1, Math.round(e.nativeEvent.contentOffset.x / width)))}
        >
          {Array.from({ length: pageCount }, (_, i) => (
            <View key={i} style={{ width, flexDirection: 'row', flexWrap: 'wrap', alignContent: 'flex-start', rowGap: spacing.lg }}>
              {tiles.slice(i * perPage, (i + 1) * perPage)}
            </View>
          ))}
        </ScrollView>
      ) : null}
      {pageCount > 1 ? (
        <View accessibilityElementsHidden importantForAccessibility="no-hide-descendants" style={{ flexDirection: 'row', justifyContent: 'center', gap: spacing.xs }}>
          {Array.from({ length: pageCount }, (_, i) => (
            <View key={i} style={{ width: spacing.sm, height: spacing.sm, borderRadius: radius.pill, backgroundColor: i === page ? colors.primaryInk : colors.border }} />
          ))}
        </View>
      ) : null}
    </View>
  );
};

/** One of the two cards side by side at the top of Home: a small grey line, a bold title and a picture at the right (Grab). */
export const ShortcutCard = ({ icon, line, title, onPress }: { icon: IconName; line: string; title: string; onPress: () => void }) => (
  <Pressable
    accessibilityRole="button"
    accessibilityLabel={`${title}, ${line}`}
    onPress={onPress}
    style={({ pressed }) => ({ ...cardBoxStyle(), flex: 1, flexDirection: 'row', alignItems: 'center', opacity: pressed ? 0.85 : 1 })}
  >
    <View style={{ flex: 1, gap: spacing.xs }}>
      <Text numberOfLines={2} style={{ ...nativeText.caption }}>{line}</Text>
      <Text numberOfLines={2} style={{ ...nativeText.h3 }}>{title}</Text>
    </View>
    <AppIcon name={icon} size={sizes.tileIcon} color={colors.primaryInk} />
  </Pressable>
);""", done_if="export const ShortcutCard")

# Customer widgets
W = "apps/customer/src/home/CustomerWidgets.tsx"
p.replace_once(W, "ProgressCard, PromoCarousel, SectionHeader, ServiceTile, TileGrid,", "ProgressCard, PromoCarousel, ServiceTile, SectionHeader, ShortcutCard, TileGrid,", done_if="ShortcutCard, TileGrid")
p.replace_once(W, "const SERVICE_TILES = 7; // plus \"All\": two rows of four\n", "", done_if=None)
p.replace_once(W, """    <View style={{ gap: spacing.md }}>
      <SectionHeader title={t('home.services')} />
      <TileGrid>
        {data.catalog.categories.slice(0, SERVICE_TILES).map((c) => (
          <ServiceTile key={c.id} icon={categoryIcon(c.name, c.icon)} label={c.name} onPress={() => router.push({ pathname: '/look-around', params: { category: c.id } })} />
        ))}
        <ServiceTile icon="grid-outline" label={t('home.allServices')} onPress={() => router.push('/look-around')} />
      </TileGrid>
    </View>
  );""", """    <TileGrid>
      {data.catalog.categories.map((c) => (
        <ServiceTile key={c.id} icon={categoryIcon(c.name, c.icon)} label={c.name} onPress={() => router.push({ pathname: '/look-around', params: { category: c.id } })} />
      ))}
      <ServiceTile icon="grid-outline" label={t('home.allServices')} onPress={() => router.push('/look-around')} />
    </TileGrid>
  );""", done_if="    <TileGrid>\n      {data.catalog.categories.map")
p.replace_once(W, """  return <Banner tone="strong" icon="flash" title={t('home.requestNow.title')} body={t('home.requestNow.body')} actionLabel={t('c.home.requestNow')} onPress={() => router.push(data.signedIn ? '/request/new' : '/sign-in')} />;""",
"""  return (
    <View style={{ flexDirection: 'row', gap: spacing.md }}>
      <ShortcutCard icon="flash" line={t('home.requestNow.title')} title={t('c.home.requestNow')} onPress={() => router.push(data.signedIn ? '/request/new' : '/sign-in')} />
      <ShortcutCard icon="map-outline" line={t('home.lookAround.line')} title={t('c.home.title')} onPress={() => router.push('/look-around')} />
    </View>
  );""", done_if="<ShortcutCard icon=\"flash\"")

# Home screen
I = "apps/customer/app/(tabs)/index.tsx"
p.replace_once(I, "import { ScrollView } from 'react-native';", "import { ScrollView, View } from 'react-native';", done_if="ScrollView, View }")
p.replace_once(I, "import { colors, luminance } from '@lelelolo/tokens';", "import { colors, luminance, spacing } from '@lelelolo/tokens';", done_if="luminance, spacing }")
p.replace_once(I, "import { HomeHeader, HomeSheet, SearchBar } from '@lelelolo/ui';", "import { HeaderButton, HomeHeader, HomeSheet, SearchBar } from '@lelelolo/ui';", done_if="HeaderButton, HomeHeader")
p.replace_once(I, "import { greetingKey } from '../../src/home/greeting';\n", "", done_if=None)
p.replace_once(I, "/** Home (Grab-style): coloured header with a greeting and search, then the widgets the admin switched on, in the admin's order. */",
               "/** Home (Grab, IMG_5757): a slim coloured header (Scan, search, Rewards, Account), then the widgets the admin switched on, in the admin's order. */", done_if="a slim coloured header")
p.replace_once(I, """      <HomeHeader greeting={t(greetingKey(new Date().getHours()))}>
        <SearchBar placeholder={t('home.search')} onPress={() => router.push('/look-around')} />
      </HomeHeader>
      <HomeSheet>""", """      <HomeHeader>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
          <HeaderButton icon="scan-outline" label={t('scan.title')} onPress={() => router.push('/scan')} />
          <View style={{ flex: 1 }}>
            <SearchBar placeholder={t('home.search')} onPress={() => router.push('/look-around')} />
          </View>
          <HeaderButton icon="gift-outline" label={t('tab.rewards')} onPress={() => router.push('/rewards')} />
          <HeaderButton icon="person-circle-outline" label={t('tab.account')} onPress={() => router.push('/account')} />
        </View>
      </HomeHeader>
      <HomeSheet flat>""", done_if="<HomeSheet flat>")

# i18n
p.replace_once("packages/i18n/src/messages/en.ts", "  'home.search': 'Search for a service or shop',\n", "  'home.search': 'Search for a service or shop',\n  'home.lookAround.line': 'See vendors on the map',\n", done_if="'home.lookAround.line'")
p.replace_once("packages/i18n/src/messages/th.ts", "  'home.search': 'ค้นหาบริการหรือร้านค้า',\n", "  'home.search': 'ค้นหาบริการหรือร้านค้า',\n  'home.lookAround.line': 'ดูผู้ให้บริการบนแผนที่',\n", done_if="'home.lookAround.line'")
p.apply()
