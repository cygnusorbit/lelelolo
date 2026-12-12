// A franchise territory is a ring of [lat, lng] points. These helpers mirror app.ring_problem / app.point_in_ring in migration 0024;
// the database stays the authority (it also refuses overlaps), this only lets the website explain a mistake before sending.

export type LatLng = readonly [number, number];
export type RingProblem = 'count' | 'range' | 'duplicate' | 'line' | 'crossing';

export const MIN_TERRITORY_POINTS = 3;
export const MAX_TERRITORY_POINTS = 200;

/** Reads the stored jsonb. Anything that is not a list of number pairs gives null. */
export const parseTerritory = (raw: unknown): LatLng[] | null => {
  if (!Array.isArray(raw)) return null;
  const out: LatLng[] = [];
  for (const p of raw) {
    if (!Array.isArray(p) || p.length !== 2 || typeof p[0] !== 'number' || typeof p[1] !== 'number') return null;
    out.push([p[0], p[1]]);
  }
  return out;
};

/** A closing point that repeats the first is dropped (the database does the same). */
export const openRing = (ring: readonly LatLng[]): LatLng[] => {
  const last = ring[ring.length - 1];
  const first = ring[0];
  return ring.length > MIN_TERRITORY_POINTS && first && last && first[0] === last[0] && first[1] === last[1] ? ring.slice(0, -1) : [...ring];
};

const cross = (a: LatLng, b: LatLng, c: LatLng): number => (b[1] - a[1]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[1] - a[1]);
const segmentsCross = (a: LatLng, b: LatLng, c: LatLng, d: LatLng): boolean => cross(a, b, c) * cross(a, b, d) < 0 && cross(c, d, a) * cross(c, d, b) < 0;
const onSegment = (p: LatLng, a: LatLng, b: LatLng): boolean => Math.abs(cross(a, b, p)) < 1e-12
  && p[0] >= Math.min(a[0], b[0]) - 1e-12 && p[0] <= Math.max(a[0], b[0]) + 1e-12 && p[1] >= Math.min(a[1], b[1]) - 1e-12 && p[1] <= Math.max(a[1], b[1]) + 1e-12;

/** Why the ring cannot be a territory, or null. */
export const ringProblem = (input: readonly LatLng[]): RingProblem | null => {
  const ring = openRing(input);
  const n = ring.length;
  if (n < MIN_TERRITORY_POINTS || n > MAX_TERRITORY_POINTS) return 'count';
  if (ring.some(([lat, lng]) => lat < -90 || lat > 90 || lng < -180 || lng > 180 || !Number.isFinite(lat) || !Number.isFinite(lng))) return 'range';
  let area = 0;
  for (let i = 0; i < n; i += 1) {
    const a = ring[i] as LatLng;
    const b = ring[(i + 1) % n] as LatLng;
    if (a[0] === b[0] && a[1] === b[1]) return 'duplicate';
    area += a[1] * b[0] - b[1] * a[0];
  }
  for (let i = 0; i < n; i += 1) {
    for (let k = i + 2; k < n; k += 1) {
      if (i === 0 && k === n - 1) continue;
      if (segmentsCross(ring[i] as LatLng, ring[(i + 1) % n] as LatLng, ring[k] as LatLng, ring[(k + 1) % n] as LatLng)) return 'crossing';
    }
  }
  return Math.abs(area) / 2 < 1e-8 ? 'line' : null;
};

/** 1 inside, 0 on the border, -1 outside. */
export const pointInRing = (point: LatLng, ring: readonly LatLng[]): 1 | 0 | -1 => {
  const n = ring.length;
  let inside = false;
  for (let i = 0; i < n; i += 1) {
    const a = ring[i] as LatLng;
    const b = ring[(i + 1) % n] as LatLng;
    if (onSegment(point, a, b)) return 0;
    if ((a[0] > point[0]) !== (b[0] > point[0]) && point[1] < ((b[1] - a[1]) * (point[0] - a[0])) / (b[0] - a[0]) + a[1]) inside = !inside;
  }
  return inside ? 1 : -1;
};
