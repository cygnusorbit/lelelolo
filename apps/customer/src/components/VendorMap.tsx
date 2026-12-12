import { useMemo, useRef, useState } from 'react';
import { Image, Pressable, Text, View } from 'react-native';
import MapView, { Marker, type Region } from 'react-native-maps';
import { translate } from '@lelelolo/i18n';
import { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';
import { clusterPins, type Bounds, type SearchResult } from '@lelelolo/discovery';
import type { GeoPoint } from '@lelelolo/types';
import type { CategoryInfo } from '../data/seed';

type Props = {
  center: GeoPoint;
  results: readonly SearchResult[];
  categories: readonly CategoryInfo[];
  selectedId: string | null;
  photoUrl?: (path: string) => string | null;
  onSelect: (id: string | null) => void;
  onBoundsChange: (b: Bounds | undefined) => void;
};

const regionToZoom = (r: Region): number => Math.max(1, Math.min(20, Math.log2(360 / Math.max(r.latitudeDelta, 0.0001))));
const regionToBounds = (r: Region): Bounds => ({
  north: r.latitude + r.latitudeDelta / 2, south: r.latitude - r.latitudeDelta / 2,
  east: r.longitude + r.longitudeDelta / 2, west: r.longitude - r.longitudeDelta / 2,
});

/** A map pin that can show the shop's profile photo. A map marker is drawn once as a picture, so it keeps tracking its view only until the photo has loaded (or failed). */
const PhotoMarker = ({ coordinate, onPress, label, badge, active, photo }: { coordinate: { latitude: number; longitude: number }; onPress: () => void; label: string; badge?: string; active?: boolean; photo: string | null }) => {
  const [settled, setSettled] = useState(photo === null);
  return (
    <Marker coordinate={coordinate} onPress={onPress} tracksViewChanges={!settled}>
      <Pin label={label} badge={badge} active={active} photo={photo} onSettled={() => setSettled(true)} />
    </Marker>
  );
};

const Pin = ({ label, badge, active, photo, onSettled }: { label: string; badge?: string; active?: boolean; photo?: string | null; onSettled?: () => void }) => (
  <View style={{ width: sizes.pin, height: sizes.pin, borderRadius: radius.pill, backgroundColor: active ? colors.primary : colors.surface, borderWidth: sizes.borderThick, borderColor: colors.primary, alignItems: 'center', justifyContent: 'center' }}>
    {photo ? (
      <Image accessibilityIgnoresInvertColors source={{ uri: photo }} onLoad={onSettled} onError={onSettled} style={{ width: sizes.pin - sizes.borderThick * 2, height: sizes.pin - sizes.borderThick * 2, borderRadius: radius.pill }} />
    ) : <Text style={{ color: active ? colors.primaryText : colors.primaryInk, fontWeight: '700', fontSize: fontSizes.body }}>{label}</Text>}
    {badge ? <Text style={{ position: 'absolute', bottom: -spacing.md, fontSize: fontSizes.caption, color: colors.textMuted }}>{badge}</Text> : null}
  </View>
);

/** Pins cluster when zoomed out; "Search this area" appears after the map is panned (design: Look Around). */
export const VendorMap = ({ center, results, categories, selectedId, photoUrl, onSelect, onBoundsChange }: Props) => {
  const mapRef = useRef<MapView>(null);
  const [region, setRegion] = useState<Region>({ latitude: center.lat, longitude: center.lng, latitudeDelta: 0.12, longitudeDelta: 0.12 });
  const [panned, setPanned] = useState(false);

  const clusters = useMemo(() => clusterPins(results, regionToZoom(region)), [results, region]);

  return (
    <View style={{ flex: 1 }}>
      <MapView
        ref={mapRef}
        style={{ flex: 1 }}
        initialRegion={region}
        onRegionChangeComplete={(r) => { setRegion(r); setPanned(true); }}
        onPress={() => onSelect(null)}
      >
        {clusters.map((c) => {
          const first = c.members[0];
          if (!first) return null;
          if (c.members.length > 1) {
            return (
              <Marker key={`c-${first.id}`} coordinate={{ latitude: c.center.lat, longitude: c.center.lng }}
                onPress={() => mapRef.current?.animateToRegion({ latitude: c.center.lat, longitude: c.center.lng, latitudeDelta: region.latitudeDelta / 3, longitudeDelta: region.longitudeDelta / 3 })}>
                <Pin label={String(c.members.length)} />
              </Marker>
            );
          }
          const cat = categories.find((x) => x.id === first.categoryId)?.name ?? '';
          return (
            <PhotoMarker key={first.id} coordinate={{ latitude: first.location.lat, longitude: first.location.lng }} onPress={() => onSelect(first.id)}
              label={first.name.charAt(0)} badge={cat.slice(0, 3)} active={first.id === selectedId} photo={first.photoPath && photoUrl ? photoUrl(first.photoPath) : null} />
          );
        })}
      </MapView>
      {panned ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={translate('v.searchArea')}
          onPress={() => { onBoundsChange(regionToBounds(region)); setPanned(false); }}
          style={{ position: 'absolute', top: spacing.md, alignSelf: 'center', backgroundColor: colors.primary, borderRadius: radius.pill, paddingHorizontal: spacing.lg, minHeight: minHitArea, justifyContent: 'center' }}
        >
          <Text style={{ color: colors.primaryText, fontSize: fontSizes.body, fontWeight: '500' }}>{translate('v.searchArea')}</Text>
        </Pressable>
      ) : null}
    </View>
  );
};
