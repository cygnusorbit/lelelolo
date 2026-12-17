"""Patch 212: the customer's order page shows a map with the vendor's live pin and the customer's own position while the vendor is on the way.
MASTER_PLAN line 44 ("the customer sees the vendor's pin moving toward them"). The customer's position stays on the phone; nothing new is stored or sent."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("212_tracking_map")
p.create("apps/customer/src/components/TrackingMap.tsx", """import { useEffect, useRef } from 'react';
import { View } from 'react-native';
import MapView, { Marker, Polyline } from 'react-native-maps';
import { translate } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing } from '@lelelolo/tokens';
import type { GeoPoint } from '@lelelolo/types';

/** The vendor's live pin and the customer's own position, joined by a straight line (not a road route). The map follows the vendor as the pin moves. */
export const TrackingMap = ({ vendor, mine }: { vendor: GeoPoint; mine: GeoPoint }) => {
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
        <Polyline coordinates={[{ latitude: vendor.lat, longitude: vendor.lng }, { latitude: mine.lat, longitude: mine.lng }]} strokeColor={colors.primary} strokeWidth={sizes.borderThick} />
        <Marker coordinate={{ latitude: vendor.lat, longitude: vendor.lng }} title={translate('track.onTheWay')} pinColor={colors.primary} />
        <Marker coordinate={{ latitude: mine.lat, longitude: mine.lng }} pinColor={colors.success} />
      </MapView>
    </View>
  );
};
""")
O = "apps/customer/app/orders/[id].tsx"
p.replace_once(O, "import { Safety } from '../../src/components/Safety';", "import { Safety } from '../../src/components/Safety';\nimport { TrackingMap } from '../../src/components/TrackingMap';")
p.replace_once(O, "      {onTheWay ? <TrackingCard", "      {onTheWay && vendorLocation && mine ? <TrackingMap vendor={vendorLocation} mine={mine} /> : null}\n      {onTheWay ? <TrackingCard")
p.apply()
