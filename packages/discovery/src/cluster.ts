import type { GeoPoint } from '@lelelolo/types';

export type Cluster<T> = { center: GeoPoint; members: T[] };

/** Grid clustering: pins closer than one cell merge. Cell size halves with every zoom level. */
export const clusterPins = <T extends { location: GeoPoint }>(items: readonly T[], zoom: number, cellPx = 60): Cluster<T>[] => {
  const degPerPx = 360 / (256 * 2 ** zoom);
  const cell = degPerPx * cellPx;
  const buckets = new Map<string, T[]>();
  for (const it of items) {
    const key = `${Math.floor(it.location.lat / cell)}:${Math.floor(it.location.lng / cell)}`;
    const list = buckets.get(key);
    if (list) list.push(it);
    else buckets.set(key, [it]);
  }
  return [...buckets.values()].map((members) => ({
    members,
    center: {
      lat: members.reduce((s, m) => s + m.location.lat, 0) / members.length,
      lng: members.reduce((s, m) => s + m.location.lng, 0) / members.length,
    },
  }));
};
