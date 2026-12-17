import { Image, Text, View } from 'react-native';
import { translate } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { etaMinutes, formatAge, formatDistance, locationFreshness, roadMinutes } from '@lelelolo/types';
import { Card } from './Card';

export type TrackingCardProps = {
  /** Straight-line distance from the vendor to the customer, or null when not known. */
  distanceM: number | null;
  /** The vendor's last position time, or null when nothing is shared yet. */
  updatedAtMs: number | null;
  nowMs: number;
  /** The road distance and time when a road route is known; the straight-line estimate is used when it is not. */
  road?: { distanceM: number; seconds: number } | null;
};

/** "On the way": distance, a rough arrival time, and whether the position is live or last seen. */
export const TrackingCard = ({ distanceM, updatedAtMs, nowMs, road }: TrackingCardProps) => {
  const live = updatedAtMs !== null && locationFreshness(updatedAtMs, nowMs) === 'live';
  return (
    <Card>
      <Text style={{ ...nativeText.h2 }}>{translate('track.onTheWay')}</Text>
      {updatedAtMs === null || distanceM === null ? (
        <Text style={{ ...nativeText.bodyMuted }}>{translate('track.waiting')}</Text>
      ) : (
        <>
          <Text style={{ ...nativeText.body }}>{road ? translate('track.awayEta', { distance: formatDistance(road.distanceM), minutes: roadMinutes(road.seconds) }) : translate('track.awayEta', { distance: formatDistance(distanceM), minutes: etaMinutes(distanceM) })}</Text>
          <Text accessibilityLiveRegion="polite" style={{ ...nativeText.caption, color: live ? colors.success : colors.warning }}>
            {live ? translate('track.live') : translate('track.lastSeen', { age: formatAge(updatedAtMs, nowMs) })}
          </Text>
        </>
      )}
      <Text style={{ ...nativeText.caption }}>{translate(road ? 'track.estimateRoad' : 'track.estimate')}</Text>
    </Card>
  );
};

export type PhotoTile = { id: string; url: string | null; label: string };

/** A row-wrapped grid of order photos with their kind underneath. */
export const PhotoGrid = ({ photos }: { photos: readonly PhotoTile[] }) => (
  <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
    {photos.map((p) => (
      <View key={p.id} style={{ gap: spacing.xs }}>
        {p.url
          ? <Image accessibilityLabel={translate('photo.photoOf', { label: p.label })} source={{ uri: p.url }} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.md }} />
          : <View accessibilityLabel={translate('photo.loading')} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.md, backgroundColor: colors.border }} />}
        <Text style={{ ...nativeText.caption }}>{p.label}</Text>
      </View>
    ))}
  </View>
);
