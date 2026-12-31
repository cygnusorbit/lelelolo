import { Children, Fragment, useState, type ReactNode } from 'react';
import { Image, Pressable, ScrollView, Text, View, type ImageSourcePropType } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { cardShadow, colors, currentLook, fontSizes, fontWeights, minHitArea, radius, readableText, scaledToText, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { notificationTimeText, type InboxItem } from '@lelelolo/types';
import { useT } from '@lelelolo/i18n';
import { AppIcon, type IconName } from './AppIcon';
import { Button } from './Button';
import { Card, cardBoxStyle } from './Card';

// Grab-style building blocks shared by both apps: coloured home header with a search bar, service tiles, banners,
// grouped menu rows, the messages inbox and the standard empty state.

/** The part of a home screen behind the clock and battery. First child of the home ScrollView, with stickyHeaderIndices={[0]}: it stays while the rest scrolls, so the clock is always readable. */
export const HomeStatusStrip = () => <View style={{ height: useSafeAreaInsets().top, backgroundColor: colors.header }} />;

/** The coloured top of a home screen, under HomeStatusStrip (which clears the status bar). Without a greeting it is the slim Grab header that only holds `children`. */
export const HomeHeader = ({ greeting, children }: { greeting?: string; children?: ReactNode }) => {
  return (
    <View style={{ backgroundColor: colors.header, paddingTop: spacing.lg, paddingHorizontal: spacing.lg, paddingBottom: greeting ? spacing.xxl + spacing.lg : spacing.lg, gap: spacing.md }}>
      {greeting ? <Text accessibilityRole="header" numberOfLines={2} style={{ ...nativeText.h1, color: colors.onHeader }}>{greeting}</Text> : null}
      {children}
    </View>
  );
};

/** The white area under HomeHeader that holds the widgets. By default it overlaps the header with rounded top corners; `flat` starts straight under the header, like Grab's home. */
export const HomeSheet = ({ children, flat = false }: { children: ReactNode; flat?: boolean }) => (
  <View style={flat
    ? { backgroundColor: colors.background, paddingTop: spacing.lg, paddingHorizontal: spacing.lg, paddingBottom: spacing.xxl, gap: spacing.xl }
    : { marginTop: -spacing.xl, backgroundColor: colors.background, borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, paddingTop: spacing.xl, paddingHorizontal: spacing.lg, paddingBottom: spacing.xxl, gap: spacing.xl }}>
    {children}
  </View>
);

/** A search field look-alike that opens the search screen. */
export const SearchBar = ({ placeholder, onPress }: { placeholder: string; onPress: () => void }) => (
  <Pressable
    accessibilityRole="search"
    accessibilityLabel={placeholder}
    onPress={onPress}
    style={({ pressed }) => ({ minHeight: sizes.searchBar, borderRadius: radius.pill, backgroundColor: colors.background, flexDirection: 'row', alignItems: 'center', gap: spacing.sm, paddingHorizontal: spacing.lg, opacity: pressed ? 0.9 : 1 })}
  >
    <AppIcon name="search" color={colors.textMuted} />
    <Text numberOfLines={1} style={{ ...nativeText.bodyMuted, flex: 1 }}>{placeholder}</Text>
  </Pressable>
);

/** A round button for the home header (Scan, Rewards, Account). The picture is decorative; the label is what a screen reader says. */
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
);

/** One service: a big picture with no box and its name underneath, five in a row (TileGrid). The admin's own picture first, then the coloured starting picture, then a line icon (Appearance, Pictures and icons). */
export const ServiceTile = ({ icon, label, onPress, width, imageUrl, art = null, badge }: { icon: IconName; label: string; onPress: () => void; width?: number; imageUrl?: string | null; art?: ImageSourcePropType | null; badge?: string }) => {
  const { serviceIcons, serviceIconSize: size } = currentLook();
  const picture = imageUrl ? { uri: imageUrl } : serviceIcons === 'coloured' ? art : null;
  return (
  <Pressable accessibilityRole="button" accessibilityLabel={label} onPress={onPress} style={({ pressed }) => ({ width: width ?? `${100 / TILES_PER_ROW}%`, alignItems: 'center', gap: spacing.xs, opacity: pressed ? 0.7 : 1 })}>
    <View style={{ width: sizes.tile, height: sizes.tile, alignItems: 'center', justifyContent: 'center' }}>
      {picture ? <Image accessibilityIgnoresInvertColors source={picture} style={{ width: size, height: size }} resizeMode="contain" /> : <AppIcon name={icon} size={Math.min(size, sizes.serviceIcon)} color={colors.lineIcon} />}
      {badge ? (
        <View style={{ position: 'absolute', top: 0, right: -spacing.sm, paddingHorizontal: spacing.xs, borderRadius: radius.sm, backgroundColor: colors.offer }}>
          <Text numberOfLines={1} style={{ ...nativeText.label, color: colors.onOffer }}>{badge}</Text>
        </View>
      ) : null}
    </View>
    <Text numberOfLines={2} style={{ ...nativeText.caption, color: colors.text, alignSelf: 'stretch', textAlign: 'center' }}>{label}</Text>
  </Pressable>
  );
};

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

/** The tag on a picture: Offer, -20%. It sits in the bottom left corner; the picture's box must hide what sticks out. */
export const OfferTag = ({ label }: { label: string }) => (
  <View style={{ position: 'absolute', left: 0, bottom: 0, paddingHorizontal: spacing.sm, paddingVertical: spacing.xs, borderTopRightRadius: radius.md, backgroundColor: colors.offer }}>
    <Text numberOfLines={1} style={{ ...nativeText.label, color: colors.onOffer }}>{label}</Text>
  </View>
);

const BANNER_RATIO = 390 / 240; // the same shape as the advice on the website (1170 x 720)
/**
 * The Country banner: a picture over the full width of Home that runs into a band of its own colour, with the title, one line of text and, below them, a row of cards.
 * It cancels the side padding of the sheet it stands in.
 */
export const CountryBanner = ({ picture, background, title, body, onPress, children }: { picture: ImageSourcePropType; background: string; title: string; body: string; onPress: () => void; children?: ReactNode }) => {
  const ink = readableText(background);
  return (
    <View style={{ marginHorizontal: -spacing.lg }}>
      <Pressable accessibilityRole="button" accessibilityLabel={`${title}. ${body}`} onPress={onPress} style={({ pressed }) => ({ opacity: pressed ? 0.9 : 1 })}>
        {/* The box sets the height: a picture that is part of the app would otherwise bring its own size. */}
        <View style={{ width: '100%', aspectRatio: BANNER_RATIO }}><Image accessibilityIgnoresInvertColors source={picture} resizeMode="cover" style={{ width: '100%', height: '100%' }} /></View>
        <View style={{ backgroundColor: background, paddingHorizontal: spacing.lg, paddingTop: spacing.md, paddingBottom: spacing.lg, gap: spacing.xs }}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
            <Text accessibilityRole="header" numberOfLines={2} style={{ ...nativeText.h1, color: ink, flexShrink: 1 }}>{title}</Text>
            <View style={{ width: sizes.badge + spacing.xs, height: sizes.badge + spacing.xs, borderRadius: radius.control, backgroundColor: ink, alignItems: 'center', justifyContent: 'center' }}>
              <AppIcon name="chevron-forward" color={background} />
            </View>
          </View>
          {body !== '' ? <Text numberOfLines={2} style={{ ...nativeText.body, color: ink }}>{body}</Text> : null}
        </View>
      </Pressable>
      {children ? <View style={{ backgroundColor: background, paddingLeft: spacing.lg, paddingBottom: spacing.lg }}>{children}</View> : null}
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
);

/**
 * A promotion or call-to-action card. 'soft' is a light tint of the brand colour with dark text;
 * 'strong' uses the darker brand ink so white text stays readable whatever primary colour the admin picks.
 */
export const Banner = ({ icon, title, body, actionLabel, onPress, tone = 'soft', picture }: { icon: IconName; title: string; body: string; actionLabel: string; onPress: () => void; tone?: 'soft' | 'strong'; /** Drawn at the right instead of the icon. */ picture?: ImageSourcePropType }) => {
  const strong = tone === 'strong';
  const fore = strong ? colors.onPrimaryInk : colors.text;
  return (
    <View style={{ backgroundColor: strong ? colors.primaryInk : colors.primarySoft, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
        {picture ? null : <AppIcon name={icon} color={strong ? colors.onPrimaryInk : colors.primaryInk} size={sizes.tileIcon} />}
        <Text accessibilityRole="header" style={{ ...nativeText.h2, color: strong ? colors.onPrimaryInk : colors.primaryInk, flex: 1 }}>{title}</Text>
        {picture ? <Image accessibilityIgnoresInvertColors source={picture} resizeMode="contain" style={{ width: sizes.tile, height: sizes.tile }} /> : null}
      </View>
      <Text style={{ ...nativeText.body, color: fore }}>{body}</Text>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={actionLabel}
        onPress={onPress}
        style={({ pressed }) => ({ alignSelf: 'flex-start', minHeight: minHitArea, justifyContent: 'center', paddingHorizontal: spacing.lg, borderRadius: radius.pill, backgroundColor: strong ? colors.background : colors.primaryInk, opacity: pressed ? 0.85 : 1 })}
      >
        <Text style={{ ...nativeText.h3, color: strong ? colors.primaryInk : colors.onPrimaryInk }}>{actionLabel}</Text>
      </Pressable>
    </View>
  );
};

/** Three numbers side by side (vendor home). */
export const StatRow = ({ stats }: { stats: readonly { label: string; value: string }[] }) => (
  <View style={{ flexDirection: 'row', gap: spacing.sm }}>
    {stats.map((s) => (
      <View key={s.label} accessible accessibilityLabel={`${s.label}: ${s.value}`} style={{ flex: 1, backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, gap: spacing.xs, borderWidth: sizes.borderThin, borderColor: colors.border }}>
        <Text style={{ ...nativeText.h1 }}>{s.value}</Text>
        <Text numberOfLines={2} style={{ ...nativeText.caption }}>{s.label}</Text>
      </View>
    ))}
  </View>
);

/** A rounded group of rows with thin lines between them. `indent` starts the lines after the row icon (MenuRow). */
export const MenuGroup = ({ children, indent = true }: { children: ReactNode; indent?: boolean }) => {
  const rows = Children.toArray(children);
  return (
    <View style={{ backgroundColor: colors.background, borderRadius: radius.lg, borderWidth: sizes.borderThin, borderColor: colors.border, overflow: 'hidden' }}>
      {rows.map((row, i) => (
        <Fragment key={i}>
          {i > 0 ? <View style={{ height: sizes.borderThin, backgroundColor: colors.border, marginLeft: indent ? spacing.lg + sizes.rowIcon + spacing.md : 0 }} /> : null}
          {row}
        </Fragment>
      ))}
    </View>
  );
};

/** One tappable row: icon, label, optional detail or count, and an arrow. */
export const MenuRow = ({ icon, label, detail, badge = 0, onPress }: { icon: IconName; label: string; detail?: string; badge?: number; onPress: () => void }) => (
  <Pressable
    accessibilityRole="button"
    accessibilityLabel={badge > 0 ? `${label}, ${badge}` : label}
    onPress={onPress}
    style={({ pressed }) => ({ minHeight: sizes.listRow, flexDirection: 'row', alignItems: 'center', gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: spacing.sm, backgroundColor: pressed ? colors.surface : colors.background })}
  >
    <View style={{ width: sizes.rowIcon, height: sizes.rowIcon, borderRadius: radius.pill, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
      <AppIcon name={icon} color={colors.primaryInk} />
    </View>
    <View style={{ flex: 1, gap: spacing.xs }}>
      <Text style={{ ...nativeText.row }}>{label}</Text>
      {detail ? <Text numberOfLines={1} style={{ ...nativeText.caption }}>{detail}</Text> : null}
    </View>
    {badge > 0 ? <CountBadge n={badge} /> : null}
    <AppIcon name="chevron-forward" color={colors.textMuted} />
  </Pressable>
);

/** The round button that floats at the bottom right of a home screen, above the tabs (Grab). The parent must fill the screen (flex 1). */
export const FloatingButton = ({ icon, label, onPress }: { icon: IconName; label: string; onPress: () => void }) => (
  <Pressable
    accessibilityRole="button"
    accessibilityLabel={label}
    onPress={onPress}
    style={({ pressed }) => ({ position: 'absolute', right: spacing.lg, bottom: spacing.lg, width: sizes.button, height: sizes.button, borderRadius: radius.pill, backgroundColor: colors.background, borderWidth: sizes.borderThin, borderColor: colors.border, ...cardShadow(), alignItems: 'center', justifyContent: 'center', opacity: pressed ? 0.9 : 1 })}
  >
    <AppIcon name={icon} size={sizes.tileIcon} color={colors.primaryInk} />
  </Pressable>
);

/** A pinned system thread at the top of Messages (Grab: Latest updates, Super deals): round picture, bold title, one grey line, time and an unread count. */
/** A picture card (Grab "Most popular" / Favourites): picture on top, title and a muted line under it. Two fit side by side. */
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

export const ThreadRow = ({ icon, title, line, time, unread, onPress }: { icon: IconName; title: string; line: string; time?: string; unread: number; onPress: () => void }) => (
  <Pressable
    accessibilityRole="button"
    accessibilityLabel={unread > 0 ? `${title}, ${unread}, ${line}` : `${title}, ${line}`}
    onPress={onPress}
    style={({ pressed }) => ({ flexDirection: 'row', alignItems: 'center', gap: spacing.md, padding: spacing.lg, backgroundColor: pressed ? colors.surface : colors.background })}
  >
    <View style={{ width: sizes.rowIcon + spacing.sm, height: sizes.rowIcon + spacing.sm, borderRadius: radius.pill, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
      <AppIcon name={icon} color={colors.primaryInk} />
    </View>
    <View style={{ flex: 1, gap: spacing.xs }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
        <Text numberOfLines={1} style={{ flex: 1, ...nativeText.h3 }}>{title}</Text>
        {time ? <Text style={{ ...nativeText.caption }}>{time}</Text> : null}
      </View>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
        <Text numberOfLines={1} style={{ ...nativeText.body, color: unread > 0 ? colors.text : colors.textMuted, flex: 1 }}>{line}</Text>
        {unread > 0 ? <CountBadge n={unread} /> : null}
      </View>
    </View>
  </Pressable>
);

/** A small round count (unread messages, notifications). Uses the darker brand ink so the white number stays readable. */
export const CountBadge = ({ n }: { n: number }) => (
  <View style={{ minWidth: scaledToText(sizes.badge), minHeight: scaledToText(sizes.badge), paddingHorizontal: spacing.xs, borderRadius: radius.pill, backgroundColor: colors.primaryInk, alignItems: 'center', justifyContent: 'center' }}>
    <Text style={{ ...nativeText.label, color: colors.onPrimaryInk }}>{n > 99 ? '99+' : String(n)}</Text>
  </View>
);

/**
 * The standard empty state. A message alone (nothing yet, nothing near you) is plain grey centred text like Grab's, never a heading.
 * With help text or a next step it becomes a card with a large semibold title, the help line and the button.
 */
export const EmptyState = ({ title, help, actionLabel, onAction }: { title: string; help?: string; actionLabel?: string; onAction?: () => void }) => {
  if (!help && !(actionLabel && onAction)) {
    return <Text accessibilityRole="text" style={{ ...nativeText.bodyMuted, textAlign: 'center', paddingVertical: spacing.xl }}>{title}</Text>;
  }
  return (
    <Card>
      <Text accessibilityRole="header" style={{ ...nativeText.h3 }}>{title}</Text>
      {help ? <Text style={{ ...nativeText.bodyMuted }}>{help}</Text> : null}
      {actionLabel && onAction ? <Button label={actionLabel} onPress={onAction} /> : null}
    </Card>
  );
};

const initialOf = (name: string | null): string => (name ? Array.from(name.trim())[0]?.toUpperCase() ?? '' : '');

/** The messages inbox: one row per chat, newest first, unread chats in bold with a count. */
export const InboxList = ({ items, onOpen, emptyTitle, emptyHelp }: { items: readonly InboxItem[] | null; onOpen: (id: string) => void; emptyTitle: string; emptyHelp: string }) => {
  const t = useT();
  if (items === null) return <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text>;
  if (items.length === 0) return <EmptyState title={emptyTitle} help={emptyHelp} />;
  return (
    <MenuGroup indent={false}>
      {items.map((item) => {
        const name = item.name ?? t('msg.someone');
        const last = item.lastText ?? (item.lastHasImage ? t('msg.photo') : t('msg.noMessagesYet'));
        const unread = item.unread > 0;
        return (
          <Pressable
            key={item.id}
            accessibilityRole="button"
            accessibilityLabel={unread ? `${name}, ${t('msg.unread', { n: item.unread })}, ${last}` : `${name}, ${last}`}
            onPress={() => onOpen(item.id)}
            style={({ pressed }) => ({ flexDirection: 'row', alignItems: 'center', gap: spacing.md, padding: spacing.lg, backgroundColor: pressed ? colors.surface : colors.background })}
          >
            <View style={{ width: sizes.rowIcon + spacing.sm, height: sizes.rowIcon + spacing.sm, borderRadius: radius.pill, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
              {initialOf(item.name) ? <Text style={{ ...nativeText.h2, color: colors.primaryInk }}>{initialOf(item.name)}</Text> : <AppIcon name="chatbubble-ellipses-outline" color={colors.primaryInk} />}
            </View>
            <View style={{ flex: 1, gap: spacing.xs }}>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
                <Text numberOfLines={1} style={{ flex: 1, ...(unread ? nativeText.h3 : nativeText.body) }}>{name}</Text>
                {item.lastAtMs !== null ? <Text style={{ ...nativeText.caption }}>{notificationTimeText(item.lastAtMs)}</Text> : null}
              </View>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
                <Text numberOfLines={1} style={{ ...nativeText.body, color: unread ? colors.text : colors.textMuted, flex: 1 }}>{last}</Text>
                {unread ? <CountBadge n={item.unread} /> : null}
              </View>
            </View>
          </Pressable>
        );
      })}
    </MenuGroup>
  );
};
