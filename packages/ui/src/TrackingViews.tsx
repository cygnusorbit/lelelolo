import { Image, Text, View } from 'react-native';
import { translate } from '@lelelolo/i18n';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { etaMinutes, formatAge, formatDistance, locationFreshness } from '@lelelolo/types';
import { Card } from './Card';

export type TrackingCardProps = {
  /** Straight-line distance from the provider to the customer, or null when not known. */
  distanceM: number | null;
  /** The provider's last position time, or null when nothing is shared yet. */
  updatedAtMs: number | null;
  nowMs: number;
};

/** "On the way": distance, a rough arrival time, and whether the position is live or last seen. */
export const TrackingCard = ({ distanceM, updatedAtMs, nowMs }: TrackingCardProps) => {
  const live = updatedAtMs !== null && locationFreshness(updatedAtMs, nowMs) === 'live';
  return (
    <Card>
      <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{translate('track.onTheWay')}</Text>
      {updatedAtMs === null || distanceM === null ? (
        <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{translate('track.waiting')}</Text>
      ) : (
        <>
          <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{translate('track.awayEta', { distance: formatDistance(distanceM), minutes: etaMinutes(distanceM) })}</Text>
          <Text accessibilityLiveRegion="polite" style={{ color: live ? colors.success : colors.warning, fontSize: fontSizes.caption }}>
            {live ? translate('track.live') : translate('track.lastSeen', { age: formatAge(updatedAtMs, nowMs) })}
          </Text>
        </>
      )}
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{translate('track.estimate')}</Text>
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
        <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{p.label}</Text>
      </View>
    ))}
  </View>
);
