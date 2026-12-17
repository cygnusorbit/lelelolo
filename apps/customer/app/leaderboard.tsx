import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Image, Pressable, Text, View } from 'react-native';
import type { LeaderEntry } from '@lelelolo/types';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, radius, sizes, spacing } from '@lelelolo/tokens';
import { Card, Chip, EmptyState, Screen, ToggleSwitch } from '@lelelolo/ui';
import { useCatalog } from '../src/data/useCatalog';
import { useApis, useAuth } from '../src/state/session';

/** Leaderboard (plan: Top rated badge and Leaderboard): the best-rated vendors by weighted stars, for a service and, if the customer wants, only their own territory. */
export default function LeaderboardScreen() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const { categories } = useCatalog();
  const [category, setCategory] = useState<string | null>(null);
  const [mineOnly, setMineOnly] = useState(false);
  const [territory, setTerritory] = useState<string | null>(null);
  const [rows, setRows] = useState<LeaderEntry[] | null>(null);

  useEffect(() => {
    if (!apis || status !== 'signed_in') return;
    void apis.rewards.myTerritory().then((r) => { if (r.ok) setTerritory(r.data); });
  }, [apis, status]);
  useEffect(() => {
    if (!apis) return;
    let alive = true;
    void apis.rewards.leaderboard(category, mineOnly ? territory : null).then((r) => { if (alive) setRows(r.ok ? r.data : []); });
    return () => { alive = false; };
  }, [apis, category, mineOnly, territory]);

  return (
    <Screen scroll>
      <Text style={{ ...nativeText.bodyMuted }}>{t('leaderboard.help')}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        <Chip label={t('leaderboard.allCategories')} selected={category === null} onPress={() => setCategory(null)} />
        {categories.map((c) => <Chip key={c.id} label={c.name} selected={category === c.id} onPress={() => setCategory(c.id)} />)}
      </View>
      {territory ? <ToggleSwitch label={t('leaderboard.myTerritory')} value={mineOnly} onValueChange={setMineOnly} /> : null}
      {rows !== null && rows.length === 0 ? <EmptyState title={t('leaderboard.title')} help={t('leaderboard.empty')} /> : null}
      {(rows ?? []).map((row) => (
        <Pressable key={row.vendor_id} accessibilityRole="button" onPress={() => router.push({ pathname: '/shop/[id]', params: { id: row.vendor_id } })}>
          <Card>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
              <Text style={{ ...nativeText.h1, color: colors.primaryInk }}>{row.place}</Text>
              {row.photoPath && apis ? (
                <Image accessibilityIgnoresInvertColors source={{ uri: apis.shop.publicPhotoUrl(row.photoPath) }} style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill, backgroundColor: colors.border }} />
              ) : (
                <View style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill, backgroundColor: colors.border, alignItems: 'center', justifyContent: 'center' }}>
                  <Text style={{ ...nativeText.h2 }}>{row.shop_name.trim().charAt(0).toUpperCase()}</Text>
                </View>
              )}
              <View style={{ flex: 1 }}>
                <Text style={{ ...nativeText.h2 }}>{row.shop_name}</Text>
                <Text style={{ ...nativeText.bodyMuted }}>{`★ ${row.stars.toFixed(1)} · ${t('leaderboard.reviews', { n: row.review_count })}`}</Text>
              </View>
            </View>
          </Card>
        </Pressable>
      ))}
    </Screen>
  );
}
