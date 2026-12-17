import { useEffect, useRef } from 'react';
import { View } from 'react-native';
import MapView, { Marker, Polyline } from 'react-native-maps';
import { translate } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing } from '@lelelolo/tokens';
import type { GeoPoint } from '@lelelolo/types';

/** The vendor's live pin and the customer's own position, joined by the road route when there is one, else by a straight line. The map follows the vendor as the pin moves. */
export const TrackingMap = ({ vendor, mine, road }: { vendor: GeoPoint; mine: GeoPoint; road?: readonly GeoPoint[] | null }) => {
  const mapRef = useRef<MapView>(null);
  useEffect(() => {
    mapRef.current?.fitToCoordinates(
      [{ latitude: vendor.lat, longitude: vendor.lng }, { latitude: mine.lat, longitude: mine.lng }],
      { edgePadding: { top: spacing.xxl, right: spacing.xxl, bottom: spacing.xxl, left: spacing.xxl }, animated: true },
    );
  }, [vendor.lat, vendor.lng, mine.lat, mine.lng]);
  return (
    <View accessible accessibilityLabel={translate('track.onTheWay')} style={{ height: sizes.photo, borderRadius: radius.lg, overflow: 'hidden', borderWidth: sizes.borderThin, borderColor: colors.border }}>
      <MapView ref={mapRef} style={{ flex: 1 }} initialRegion={{ latitude: mine.lat, longitude: mine.lng, latitudeDelta: 0.02, longitudeDelta: 0.02 }} pitchEnabled={false} rotateEnabled={false}>
        <Polyline coordinates={road ? road.map((q) => ({ latitude: q.lat, longitude: q.lng })) : [{ latitude: vendor.lat, longitude: vendor.lng }, { latitude: mine.lat, longitude: mine.lng }]} strokeColor={colors.primary} strokeWidth={sizes.borderThick} />
        <Marker coordinate={{ latitude: vendor.lat, longitude: vendor.lng }} title={translate('track.onTheWay')} pinColor={colors.primary} />
        <Marker coordinate={{ latitude: mine.lat, longitude: mine.lng }} pinColor={colors.success} />
      </MapView>
    </View>
  );
};
