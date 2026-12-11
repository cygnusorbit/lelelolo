import { useEffect, useMemo, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import {
  bookableStarts, formatDay, formatLocalTime, localMidnightMs, upcomingDays, utcOffsetMinutes, type OrderView, type TimeRange,
} from '@lelelolo/types';
import { Button, Card } from '@lelelolo/ui';
import type { BookingInfo } from '@lelelolo/supabase';
import { useApis } from '../state/session';

const DAYS_AHEAD = 7;

/** Choose another free time for a booked order. Uses the same working hours and busy times as ordering; the database checks again. */
export const Reschedule = ({ order, windowMinutes, onChanged }: { order: OrderView; windowMinutes: number; onChanged: () => void }) => {
  const t = useT();
  const apis = useApis();
  const [info, setInfo] = useState<BookingInfo | null>(null);
  const [busy, setBusy] = useState<TimeRange[]>([]);
  const [dayIndex, setDayIndex] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const [nowMs] = useState(() => Date.now());

  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void (async () => {
      const b = await apis.orders.getBookingInfo(order.vendorId);
      if (!alive) return;
      if (!b.ok) { setError(b.message); return; }
      setInfo(b.data);
      const offset = utcOffsetMinutes(b.data.timeZone, nowMs);
      const first = upcomingDays(nowMs, offset, DAYS_AHEAD)[0];
      if (!first) return;
      const from = localMidnightMs(first, offset);
      const r = await apis.orders.busySlots(order.vendorId, from, from + DAYS_AHEAD * 86_400_000);
      if (alive && r.ok) setBusy(r.data.filter((x) => !(x.startMs === order.bookedStartMs && x.endMs === order.bookedEndMs)));
    })();
    return () => { alive = false; };
  }, [apis, order.vendorId, order.bookedStartMs, order.bookedEndMs, nowMs]);

  const offset = info ? utcOffsetMinutes(info.timeZone, nowMs) : 0;
  const days = useMemo(() => upcomingDays(nowMs, offset, DAYS_AHEAD), [nowMs, offset]);
  const day = days[dayIndex];
  const minutes = order.bookedStartMs !== null && order.bookedEndMs !== null ? Math.round((order.bookedEndMs - order.bookedStartMs) / 60_000) : 0;
  const starts = useMemo(
    () => (info && day && minutes > 0 ? bookableStarts({ schedule: info.schedule, day, utcOffsetMinutes: offset, durationMinutes: minutes, busy, nowMs }) : []),
    [info, day, minutes, busy, nowMs, offset],
  );

  const save = async (startMs: number) => {
    if (!apis || saving) return;
    setSaving(true); setError(null);
    const r = await apis.trust.reschedule(order.id, startMs);
    setSaving(false);
    if (r.ok) { setDone(true); onChanged(); } else setError(r.message);
  };

  return (
    <Card>
      <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '600' }}>{t('trust.reschedule.title')}</Text>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('trust.reschedule.free', { minutes: windowMinutes })}</Text>
      {done ? <Text accessibilityLiveRegion="polite" style={{ color: colors.success, fontSize: fontSizes.body }}>{t('trust.reschedule.done')}</Text> : null}
      <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('trust.reschedule.pickDay')}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {days.map((d, i) => <Button key={`${d.year}-${d.month}-${d.day}`} label={formatDay(d)} variant={i === dayIndex ? 'primary' : 'secondary'} onPress={() => setDayIndex(i)} />)}
      </View>
      <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('trust.reschedule.pickTime')}</Text>
      {starts.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('trust.reschedule.none')}</Text> : null}
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {starts.map((s) => <Button key={s} label={formatLocalTime(s, offset)} variant="secondary" disabled={saving} onPress={() => { void save(s); }} />)}
      </View>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
    </Card>
  );
};
