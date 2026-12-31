'use client';
import { useEffect, useState } from 'react';
import { sizes, spacing, colors, textStyles } from '@lelelolo/tokens';
import type { HomeApp } from '@lelelolo/types';
import { themeVar } from '../lib/webTheme';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Button, Card, Muted, Notice, Row, Switch } from './ui';

type WidgetRow = { widget_key: string; enabled: boolean; sort_order: number; from_franchise: boolean };
type Item = { key: string; enabled: boolean };

/** What each widget shows, in the admin's words (the website is English only). */
const NAMES: Readonly<Record<string, { name: string; help: string }>> = {
  wallet: { name: 'Wallet strip', help: 'Coins, their value and the level, under the search bar (signed-in customers only)' },
  services: { name: 'Service tiles', help: 'Two rows of five category icons, swipe sideways for more; tapping one opens the map on that service' },
  promos: { name: 'Promos', help: 'The Country banner with the promo cards on it (website: Promos). A Country without its own banner shows the one for everyone, else its starting picture' },
  offer_cards: { name: 'Offer cards', help: 'A row of services with a live Discount price near the customer; the Country settings page has its switch and limit' },
  notification_prompt: { name: 'Notification prompt', help: 'Card with a Turn on button, shown to signed-in customers while phone notifications are off' },
  request_now: { name: 'Request now', help: 'Two cards side by side (Request now and Look Around) and the Request now button that floats above the tabs' },
  promo_invite: { name: 'Invite banner', help: 'Invite a handyman and earn coins' },
  nearby: { name: 'Near you', help: 'Two columns of the closest vendors' },
  map_preview: { name: 'Map', help: 'Opens Look Around with the number of vendors nearby' },
  coins: { name: 'Coins and level', help: 'Rewards progress (asks guests to sign in)' },
  recent_orders: { name: 'Recent orders', help: 'The last three orders (signed-in customers only)' },
  today: { name: 'Your jobs', help: 'Open, booked today and finished' },
  new_requests: { name: 'Requests near you', help: 'How many requests wait for an offer (online only)' },
  upcoming_orders: { name: 'Coming up', help: 'The next three booked jobs' },
  rating: { name: 'Rating', help: 'Average stars and number of reviews' },
};
const APP_NAME: Readonly<Record<HomeApp, string>> = { customer: 'Customer app', vendor: 'Vendor app' };

const WidgetList = ({ app, franchiseId, scopeLabel }: { app: HomeApp; franchiseId: string | null; scopeLabel: string }) => {
  const client = getClient();
  const { busy, message, run } = useAction();
  const stored = useLoad<WidgetRow[]>(async () => (client ? client.rpc('get_home_widgets', { p_app: app, p_franchise: franchiseId }) : { data: null, error: { message: 'not connected' } }), true, franchiseId);
  const [items, setItems] = useState<Item[]>([]);
  useEffect(() => { if (stored.data) setItems(stored.data.map((w) => ({ key: w.widget_key, enabled: w.enabled }))); }, [stored.data]);
  const inherited = franchiseId !== null && (stored.data ?? []).every((w) => !w.from_franchise);
  const changed = stored.data !== null && JSON.stringify(items) !== JSON.stringify(stored.data.map((w) => ({ key: w.widget_key, enabled: w.enabled })));

  const move = (i: number, by: -1 | 1) => setItems((cur) => {
    const j = i + by;
    if (j < 0 || j >= cur.length) return cur;
    const next = [...cur];
    const a = next[i];
    const b = next[j];
    if (!a || !b) return cur;
    next[i] = b; next[j] = a;
    return next;
  });
  const save = () => run(async () => (client ? client.rpc('set_home_widgets', { p_app: app, p_franchise: franchiseId, p_keys: items.map((w) => w.key), p_enabled: items.map((w) => w.enabled) }) : { error: { message: 'not connected' } }), 'Widgets saved. Phones pick them up the next time the home screen opens.', stored.reload);
  const reset = () => {
    const what = franchiseId === null ? `Put the ${APP_NAME[app].toLowerCase()} widgets back to the default order, all on?` : `Remove ${scopeLabel}'s own list? It will use the platform list.`;
    if (!window.confirm(what)) return;
    void run(async () => (client ? client.rpc('reset_home_widgets', { p_app: app, p_franchise: franchiseId }) : { error: { message: 'not connected' } }), 'Widgets reset.', stored.reload);
  };

  return (
    <Card title={`${APP_NAME[app]}: home screen`}>
      {stored.error ? <Notice kind="error">{stored.error}</Notice> : null}
      {inherited ? <Notice kind="info">This franchise uses the platform list now. Saving gives it its own.</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <ol style={{ listStyle: 'none', margin: 0, padding: 0, display: 'flex', flexDirection: 'column', gap: spacing.sm }}>
        {items.map((w, i) => (
          <li key={w.key} style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: spacing.md, padding: spacing.md, background: themeVar.card, border: `${sizes.borderThin}px solid ${themeVar.line}`, borderRadius: themeVar.controlRadius }}>
            <span aria-hidden style={{ ...textStyles.caption, color: themeVar.muted, width: sizes.badge, textAlign: 'center' }}>{i + 1}</span>
            <span style={{ flex: 1, minWidth: sizes.railCard, display: 'flex', flexDirection: 'column', gap: spacing.xs }}>
              <span style={{ ...textStyles.h3, color: themeVar.text }}>{NAMES[w.key]?.name ?? w.key}</span>
              <span style={{ ...textStyles.caption, color: themeVar.muted }}>{NAMES[w.key]?.help ?? ''}</span>
            </span>
            <Switch label={`${w.enabled ? 'Shown' : 'Hidden'}: ${NAMES[w.key]?.name ?? w.key}`} value={w.enabled} onChange={(next) => setItems((cur) => cur.map((x) => (x.key === w.key ? { ...x, enabled: next } : x)))} />
            <Row>
              <Button label="Move up" variant="secondary" disabled={i === 0} onClick={() => move(i, -1)} />
              <Button label="Move down" variant="secondary" disabled={i === items.length - 1} onClick={() => move(i, 1)} />
            </Row>
          </li>
        ))}
      </ol>
      <Row>
        <Button label="Save widgets" disabled={busy || items.length === 0 || (!changed && !inherited)} onClick={() => { void save(); }} />
        <Button label={franchiseId === null ? 'Back to default' : 'Use platform list'} variant="secondary" disabled={busy || (franchiseId !== null && inherited)} onClick={reset} />
      </Row>
    </Card>
  );
};

/** Switch home-screen widgets on or off and change their order, for both apps, for one scope (platform or a white-label franchise). */
export const WidgetEditor = ({ franchiseId, scopeLabel }: { franchiseId: string | null; scopeLabel: string }) => (
  <>
    <Muted>{`Editing: ${scopeLabel}. Hidden widgets disappear from the home screen; the order here is the order on the phone.`}</Muted>
    <WidgetList app="customer" franchiseId={franchiseId} scopeLabel={scopeLabel} />
    <WidgetList app="vendor" franchiseId={franchiseId} scopeLabel={scopeLabel} />
  </>
);
