import { useRouter } from 'expo-router';
import { useMemo, useState } from 'react';
import { Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { AppIcon, Chip, Screen, ServiceTile } from '@lelelolo/ui';
import { useCatalog } from '../src/data/useCatalog';
import { serviceArt } from '../src/home/art';
import { categoryIcon } from '../src/home/categoryIcon';
import { useLookAround } from '../src/state/useLookAround';
import { useApis } from '../src/state/session';
import { useSearchCenter } from '../src/state/useSearchCenter';

const POPULAR_COUNT = 6;
const SERVICE_WIDTH = sizes.tile + spacing.xl;

/**
 * Search (Grab IMG_5761): back arrow and a grey search field, the services as a sideways row, and Popular searches as chips.
 * Typing and pressing search opens Look Around on the vendors whose name or service matches. Popular searches are the services with the most vendors near the person.
 */
export default function Search() {
  const t = useT();
  const router = useRouter();
  const { categories, vendors } = useCatalog();
  const apis = useApis();
  const { center } = useSearchCenter();
  const { counts } = useLookAround(vendors, center);
  const [text, setText] = useState('');
  const popular = useMemo(
    () => categories.filter((c) => (counts[c.id] ?? 0) > 0).sort((a, b) => (counts[b.id] ?? 0) - (counts[a.id] ?? 0)).slice(0, POPULAR_COUNT),
    [categories, counts],
  );
  const submit = () => {
    const q = text.trim();
    if (q !== '') router.push({ pathname: '/look-around', params: { q } });
  };
  return (
    <Screen safeTop scroll>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
        <Pressable accessibilityRole="button" accessibilityLabel={t('common.goBack')} onPress={() => router.back()} hitSlop={spacing.md}>
          <AppIcon name="arrow-back" size={sizes.tileIcon} />
        </Pressable>
        <View style={{ flex: 1, minHeight: sizes.searchBar, borderRadius: radius.md, backgroundColor: colors.surface, flexDirection: 'row', alignItems: 'center', gap: spacing.sm, paddingHorizontal: spacing.md }}>
          <AppIcon name="search" color={colors.textMuted} />
          <TextInput
            accessibilityLabel={t('home.search')}
            autoFocus
            returnKeyType="search"
            value={text}
            onChangeText={setText}
            onSubmitEditing={submit}
            placeholder={t('home.search')}
            placeholderTextColor={colors.textMuted}
            style={{ flex: 1, ...nativeText.body, paddingVertical: spacing.sm }}
          />
        </View>
      </View>
      {categories.length > 0 ? (
        <View style={{ gap: spacing.md }}>
          <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('search.services')}</Text>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.sm }}>
            {categories.map((c) => (
              <ServiceTile key={c.id} width={SERVICE_WIDTH} icon={categoryIcon(c.name, c.icon)} art={serviceArt(c.nameEn ?? c.name)} imageUrl={c.iconPath && apis ? apis.shop.categoryIconUrl(c.iconPath) : null} label={c.name} onPress={() => router.push({ pathname: '/look-around', params: { category: c.id } })} />
            ))}
          </ScrollView>
        </View>
      ) : null}
      {popular.length > 0 ? (
        <View style={{ gap: spacing.md }}>
          <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('search.popular')}</Text>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {popular.map((c) => <Chip key={c.id} label={c.name} selected={false} onPress={() => router.push({ pathname: '/look-around', params: { category: c.id } })} />)}
          </View>
        </View>
      ) : null}
    </Screen>
  );
}
