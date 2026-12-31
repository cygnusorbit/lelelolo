import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import type { DriverInfoView } from '@lelelolo/types';
import { useApis } from './AuthProvider';

const CHECK_EVERY_MS = 15_000;

/**
 * The shop this driver works for: undefined = not known yet, null = on no Team. Read again every few seconds while the screen is open, so a new
 * invitation or a removal by the shop shows without a restart. A failed check keeps the last answer and gives the reason.
 */
export const useMyTeam = (): { team: DriverInfoView | null | undefined; error: string | null; reload: () => Promise<void> } => {
  const apis = useApis();
  const [team, setTeam] = useState<DriverInfoView | null | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);
  const reload = useCallback(async () => {
    if (!apis) return;
    const r = await apis.team.myDriverInfo();
    if (r.ok) { setTeam(r.data); setError(null); } else setError(r.message);
  }, [apis]);
  useFocusEffect(useCallback(() => {
    void reload();
    const timer = setInterval(() => { void reload(); }, CHECK_EVERY_MS);
    return () => clearInterval(timer);
  }, [reload]));
  return { team, error, reload };
};
