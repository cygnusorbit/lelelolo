'use client';
import { useCallback, useEffect, useRef, useState } from 'react';
import { friendlyOrderError } from '@lelelolo/types';

/** Runs a query when the page opens, again on demand, and again whenever refreshKey changes. Errors are shown in plain words. */
export const useLoad = <T,>(run: () => PromiseLike<{ data: T | null; error: { message: string } | null }>, enabled = true, refreshKey?: unknown) => {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  // Always run the latest query: it closes over values (such as the picked franchise) that change after the page opens.
  const runRef = useRef(run);
  runRef.current = run;
  const reload = useCallback(async () => {
    const r = await runRef.current();
    if (r.error) setError(friendlyOrderError(r.error.message)); else { setError(null); setData(r.data); }
    setLoading(false);
  }, []);
  useEffect(() => { if (enabled) void reload(); }, [enabled, reload, refreshKey]);
  return { data, error, loading, reload };
};

/** Runs one action (a button press) and reports the outcome. */
export const useAction = () => {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null);
  const run = useCallback(async (action: () => PromiseLike<{ error: { message: string } | null }>, okText: string, after?: () => Promise<void>): Promise<boolean> => {
    setBusy(true); setMessage(null);
    const r = await action();
    setBusy(false);
    if (r.error) { setMessage({ kind: 'error', text: friendlyOrderError(r.error.message) }); return false; }
    setMessage({ kind: 'ok', text: okText });
    if (after) await after();
    return true;
  }, []);
  return { busy, message, run };
};
