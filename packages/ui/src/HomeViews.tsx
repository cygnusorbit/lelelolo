import { Children, Fragment, type ReactNode } from 'react';
import { Pressable, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { colors, fontSizes, fontWeights, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';
import { notificationTimeText, type InboxItem } from '@lelelolo/types';
import { useT } from '@lelelolo/i18n';
import { AppIcon, type IconName } from './AppIcon';
import { Button } from './Button';
import { Card } from './Card';

// Grab-style building blocks shared by both apps: coloured home header with a search bar, service tiles, banners,
// grouped menu rows, the messages inbox and the standard empty state.

/** The coloured top of a home screen. It clears the status bar itself (home screens have no native header). */
export const HomeHeader = ({ greeting, children }: { greeting: string; children?: ReactNode }) => {
  const insets = useSafeAreaInsets();
  return (
    <View style={{ backgroundColor: colors.primary, paddingTop: insets.top + spacing.lg, paddingHorizontal: spacing.lg, paddingBottom: spacing.xxl + spacing.lg, gap: spacing.md }}>
      <Text accessibilityRole="header" numberOfLines={2} style={{ color: colors.primaryText, fontSize: fontSizes.headline, fontWeight: fontWeights.bold }}>{greeting}</Text>
      {children}
    </View>
  );
};

/** The white sheet that overlaps the bottom of HomeHeader and holds the widgets. */
export const HomeSheet = ({ children }: { children: ReactNode }) => (
  <View style={{ marginTop: -spacing.xl, backgroundColor: colors.background, borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl, paddingTop: spacing.xl, paddingHorizontal: spacing.lg, paddingBottom: spacing.xxl, gap: spacing.xl }}>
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
    <Text numberOfLines={1} style={{ flex: 1, color: colors.textMuted, fontSize: fontSizes.body }}>{placeholder}</Text>
  </Pressable>
);

/** A section title with an optional "See all" style link on the right. */
export const SectionHeader = ({ title, actionLabel, onAction }: { title: string; actionLabel?: string; onAction?: () => void }) => (
  <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: spacing.md }}>
    <Text accessibilityRole="header" style={{ flexShrink: 1, color: colors.text, fontSize: fontSizes.title, fontWeight: fontWeights.bold }}>{title}</Text>
    {actionLabel && onAction ? (
      <Pressable accessibilityRole="link" accessibilityLabel={actionLabel} onPress={onAction} hitSlop={spacing.md} style={{ minHeight: minHitArea, justifyContent: 'center' }}>
        <Text style={{ color: colors.primaryInk, fontSize: fontSizes.body, fontWeight: fontWeights.semibold }}>{actionLabel}</Text>
      </Pressable>
    ) : null}
  </View>
);

/** One round service icon with its name underneath; four fit in a row. */
export const ServiceTile = ({ icon, label, onPress }: { icon: IconName; label: string; onPress: () => void }) => (
  <Pressable accessibilityRole="button" accessibilityLabel={label} onPress={onPress} style={({ pressed }) => ({ width: '25%', alignItems: 'center', gap: spacing.xs, opacity: pressed ? 0.7 : 1 })}>
    <View style={{ width: sizes.tile, height: sizes.tile, borderRadius: radius.lg, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
      <AppIcon name={icon} size={sizes.tileIcon} color={colors.primaryInk} />
    </View>
    <Text numberOfLines={2} style={{ width: sizes.tileColumn, textAlign: 'center', color: colors.text, fontSize: fontSizes.caption }}>{label}</Text>
  </Pressable>
);

export const TileGrid = ({ children }: { children: ReactNode }) => (
  <View style={{ flexDirection: 'row', flexWrap: 'wrap', rowGap: spacing.lg }}>{children}</View>
);

/**
 * A promotion or call-to-action card. 'soft' is a light tint of the brand colour with dark text;
 * 'strong' uses the darker brand ink so white text stays readable whatever primary colour the admin picks.
 */
export const Banner = ({ icon, title, body, actionLabel, onPress, tone = 'soft' }: { icon: IconName; title: string; body: string; actionLabel: string; onPress: () => void; tone?: 'soft' | 'strong' }) => {
  const strong = tone === 'strong';
  const fore = strong ? colors.onPrimaryInk : colors.text;
  return (
    <View style={{ backgroundColor: strong ? colors.primaryInk : colors.primarySoft, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
        <AppIcon name={icon} color={strong ? colors.onPrimaryInk : colors.primaryInk} size={sizes.tileIcon} />
        <Text accessibilityRole="header" style={{ flex: 1, color: strong ? colors.onPrimaryInk : colors.primaryInk, fontSize: fontSizes.title, fontWeight: fontWeights.bold }}>{title}</Text>
      </View>
      <Text style={{ color: fore, fontSize: fontSizes.body }}>{body}</Text>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={actionLabel}
        onPress={onPress}
        style={({ pressed }) => ({ alignSelf: 'flex-start', minHeight: minHitArea, justifyContent: 'center', paddingHorizontal: spacing.lg, borderRadius: radius.pill, backgroundColor: strong ? colors.background : colors.primaryInk, opacity: pressed ? 0.85 : 1 })}
      >
        <Text style={{ color: strong ? colors.primaryInk : colors.onPrimaryInk, fontSize: fontSizes.body, fontWeight: fontWeights.bold }}>{actionLabel}</Text>
      </Pressable>
    </View>
  );
};

/** Three numbers side by side (vendor home). */
export const StatRow = ({ stats }: { stats: readonly { label: string; value: string }[] }) => (
  <View style={{ flexDirection: 'row', gap: spacing.sm }}>
    {stats.map((s) => (
      <View key={s.label} accessible accessibilityLabel={`${s.label}: ${s.value}`} style={{ flex: 1, backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, gap: spacing.xs, borderWidth: sizes.borderThin, borderColor: colors.border }}>
        <Text style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: fontWeights.bold }}>{s.value}</Text>
        <Text numberOfLines={2} style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{s.label}</Text>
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
    style={({ pressed }) => ({ minHeight: minHitArea + spacing.md, flexDirection: 'row', alignItems: 'center', gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: spacing.sm, backgroundColor: pressed ? colors.surface : colors.background })}
  >
    <View style={{ width: sizes.rowIcon, height: sizes.rowIcon, borderRadius: radius.pill, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
      <AppIcon name={icon} color={colors.primaryInk} />
    </View>
    <View style={{ flex: 1, gap: spacing.xs }}>
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: fontWeights.medium }}>{label}</Text>
      {detail ? <Text numberOfLines={1} style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{detail}</Text> : null}
    </View>
    {badge > 0 ? <CountBadge n={badge} /> : null}
    <AppIcon name="chevron-forward" color={colors.textMuted} />
  </Pressable>
);

/** A small round count (unread messages, notifications). Uses the darker brand ink so the white number stays readable. */
export const CountBadge = ({ n }: { n: number }) => (
  <View style={{ minWidth: sizes.badge, height: sizes.badge, paddingHorizontal: spacing.xs, borderRadius: radius.pill, backgroundColor: colors.primaryInk, alignItems: 'center', justifyContent: 'center' }}>
    <Text style={{ color: colors.onPrimaryInk, fontSize: fontSizes.caption, fontWeight: fontWeights.bold }}>{n > 99 ? '99+' : String(n)}</Text>
  </View>
);

/** The standard empty state: a card with a short title, a line of help and an optional next step. */
export const EmptyState = ({ title, help, actionLabel, onAction }: { title: string; help?: string; actionLabel?: string; onAction?: () => void }) => (
  <Card>
    <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: fontWeights.semibold }}>{title}</Text>
    {help ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{help}</Text> : null}
    {actionLabel && onAction ? <Button label={actionLabel} onPress={onAction} /> : null}
  </Card>
);

const initialOf = (name: string | null): string => (name ? Array.from(name.trim())[0]?.toUpperCase() ?? '' : '');

/** The messages inbox: one row per chat, newest first, unread chats in bold with a count. */
export const InboxList = ({ items, onOpen, emptyTitle, emptyHelp }: { items: readonly InboxItem[] | null; onOpen: (id: string) => void; emptyTitle: string; emptyHelp: string }) => {
  const t = useT();
  if (items === null) return <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('common.loading')}</Text>;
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
              {initialOf(item.name) ? <Text style={{ color: colors.primaryInk, fontSize: fontSizes.title, fontWeight: fontWeights.bold }}>{initialOf(item.name)}</Text> : <AppIcon name="chatbubble-ellipses-outline" color={colors.primaryInk} />}
            </View>
            <View style={{ flex: 1, gap: spacing.xs }}>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
                <Text numberOfLines={1} style={{ flex: 1, color: colors.text, fontSize: fontSizes.body, fontWeight: unread ? fontWeights.bold : fontWeights.medium }}>{name}</Text>
                {item.lastAtMs !== null ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{notificationTimeText(item.lastAtMs)}</Text> : null}
              </View>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
                <Text numberOfLines={1} style={{ flex: 1, color: unread ? colors.text : colors.textMuted, fontSize: fontSizes.body }}>{last}</Text>
                {unread ? <CountBadge n={item.unread} /> : null}
              </View>
            </View>
          </Pressable>
        );
      })}
    </MenuGroup>
  );
};
