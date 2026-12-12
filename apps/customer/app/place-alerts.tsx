import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes } from '@lelelolo/tokens';
import { alertFor, placeAlertRadii, radiusFor, type PlaceAlert, type SavedPlace } from '@lelelolo/types';
import { Button, Card, EmptyState, Screen, ToggleSwitch } from '@lelelolo/ui';
import { useApis, useAuth, useCategories } from '../src/state/session';

/** "Tell me when a new provider opens near my place": per saved place, a distance and a switch per type of provider. Off until switched on. */
export default function PlaceAlerts() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const { categories, source } = useCategories();
  const [places, setPlaces] = useState<SavedPlace[] | null>(null);
  const [alerts, setAlerts] = useState<PlaceAlert[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!apis) return;
    const [p, a] = await Promise.all([apis.account.places(), apis.alerts.placeAlerts()]);
    if (p.ok && a.ok) { setPlaces(p.data); setAlerts(a.data); setError(null); } else setError(!p.ok ? p.message : !a.ok ? a.message : null);
  }, [apis]);
  useFocusEffect(useCallback(() => { if (status === 'signed_in') void load(); }, [status, load]));

  const change = async (placeId: string, categoryId: string, radiusM: number, on: boolean) => {
    if (!apis) return;
    const r = await apis.alerts.setPlaceAlert(placeId, categoryId, radiusM, on);
    if (r.ok) await load(); else setError(r.message);
  };
  /** A new distance applies to every alert of that place. */
  const changeRadius = async (placeId: string, radiusM: number) => {
    if (!apis) return;
    for (const a of alerts.filter((x) => x.placeId === placeId)) {
      const r = await apis.alerts.setPlaceAlert(placeId, a.categoryId, radiusM, true);
      if (!r.ok) { setError(r.message); return; }
    }
    await load();
  };

  if (status !== 'signed_in') return <Screen><EmptyState title={t('palert.title')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /></Screen>;
  return (
    <Screen scroll>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('palert.hint')}</Text>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {places === null && !error ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('common.loading')}</Text> : null}
      {places !== null && places.length === 0 ? <EmptyState title={t('palert.title')} help={t('palert.none')} actionLabel={t('place.title')} onAction={() => router.push('/places')} /> : null}
      {places !== null && places.length > 0 && source === 'sample' ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('palert.noCategories')}</Text> : null}
      {source === 'live' ? (places ?? []).map((place) => {
        const radius = radiusFor(alerts, place.id);
        return (
          <Card key={place.id}>
            <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{place.label}</Text>
            <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('palert.distance')}</Text>
            {placeAlertRadii.map((r) => (
              <Button key={r} label={t('palert.within', { km: r / 1000 })} variant={r === radius ? 'primary' : 'secondary'} onPress={() => { void changeRadius(place.id, r); }} />
            ))}
            {categories.map((c) => (
              <ToggleSwitch key={c.id} label={c.name} value={!!alertFor(alerts, place.id, c.id)} onValueChange={(on) => { void change(place.id, c.id, radius, on); }} />
            ))}
          </Card>
        );
      }) : null}
    </Screen>
  );
}
