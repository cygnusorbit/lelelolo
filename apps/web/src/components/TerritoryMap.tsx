'use client';
import 'leaflet/dist/leaflet.css';
import { useEffect, useRef } from 'react';
import type { Map as LeafletMap, LayerGroup } from 'leaflet';
import { colors, fontSizes, radius, sizes } from '@lelelolo/tokens';
import { openRing, type LatLng } from '@lelelolo/types';
import { themeVar } from '../lib/webTheme';

export type OtherArea = { id: string; name: string; ring: readonly LatLng[] };
const DEFAULT_CENTER: [number, number] = [13.7563, 100.5018]; // Bangkok, where the first franchise launches
const DEFAULT_ZOOM = 10;

/**
 * Map for drawing one franchise's area. Click the map to add a point, drag a point to move it. Other franchises' areas are shown in grey so overlaps are easy to see.
 * Without onChange the map is read-only (the franchise's own preview). Map tiles come from OpenStreetMap (attribution is shown on the map).
 * Leaflet touches the browser window, so it is loaded only after the page opens.
 */
export const TerritoryMap = ({ points, onChange, others = [], height = 420 }: { points: readonly LatLng[]; onChange?: (next: LatLng[]) => void; others?: readonly OtherArea[]; height?: number }) => {
  const host = useRef<HTMLDivElement | null>(null);
  const map = useRef<LeafletMap | null>(null);
  const layer = useRef<LayerGroup | null>(null);
  const lib = useRef<typeof import('leaflet') | null>(null);
  const latest = useRef({ points, onChange, others });
  latest.current = { points, onChange, others };
  const fitted = useRef(false);

  const draw = () => {
    const L = lib.current;
    const g = layer.current;
    const m = map.current;
    if (!L || !g || !m) return;
    const { points: pts, onChange: change, others: grey } = latest.current;
    g.clearLayers();
    for (const o of grey) L.polygon(o.ring.map((p) => [p[0], p[1]] as [number, number]), { color: colors.textMuted, weight: 1, fillOpacity: 0.12 }).bindTooltip(o.name).addTo(g);
    const ring = openRing(pts);
    if (ring.length >= 3) L.polygon(ring.map((p) => [p[0], p[1]] as [number, number]), { color: colors.primary, weight: 2, fillColor: colors.primary, fillOpacity: 0.2 }).addTo(g);
    else if (ring.length === 2) L.polyline(ring.map((p) => [p[0], p[1]] as [number, number]), { color: colors.primary, weight: 2 }).addTo(g);
    ring.forEach((p, i) => {
      const icon = L.divIcon({ className: '', iconSize: [sizes.mapPoint, sizes.mapPoint], html: `<div style="width:${sizes.mapPoint}px;height:${sizes.mapPoint}px;border-radius:${radius.pill}px;background:${colors.primary};border:2px solid ${colors.background};box-sizing:border-box;font-size:${fontSizes.caption}px;color:${colors.primaryText};text-align:center;line-height:${sizes.mapPoint - 4}px">${i + 1}</div>` });
      const marker = L.marker([p[0], p[1]] as [number, number], { icon, draggable: change !== undefined, keyboard: false }).addTo(g);
      if (change) marker.on('dragend', () => { const ll = marker.getLatLng(); change(ring.map((q, k) => (k === i ? ([ll.lat, ll.lng] as LatLng) : q))); });
    });
    if (!fitted.current) {
      const all = [...ring, ...grey.flatMap((o) => [...o.ring])];
      if (all.length > 0) { m.fitBounds(all.map((p) => [p[0], p[1]] as [number, number]), { padding: [24, 24], maxZoom: 13 }); fitted.current = true; }
    }
  };

  useEffect(() => {
    let alive = true;
    void import('leaflet').then((L) => {
      if (!alive || !host.current || map.current) return;
      lib.current = L;
      const m = L.map(host.current, { center: DEFAULT_CENTER, zoom: DEFAULT_ZOOM, scrollWheelZoom: true });
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '&copy; OpenStreetMap contributors' }).addTo(m);
      layer.current = L.layerGroup().addTo(m);
      m.on('click', (e) => {
        const { points: pts, onChange: change } = latest.current;
        if (change) change([...openRing(pts), [Math.round(e.latlng.lat * 1e6) / 1e6, Math.round(e.latlng.lng * 1e6) / 1e6]]);
      });
      map.current = m;
      draw();
    });
    return () => { alive = false; map.current?.remove(); map.current = null; layer.current = null; fitted.current = false; };
  }, []);

  useEffect(() => { draw(); }, [points, others]);

  return <div ref={host} role="application" aria-label="Territory map" style={{ height, width: '100%', borderRadius: themeVar.controlRadius, border: `${sizes.borderThin}px solid ${themeVar.line}`, overflow: 'hidden', background: colors.surface }} />;
};
