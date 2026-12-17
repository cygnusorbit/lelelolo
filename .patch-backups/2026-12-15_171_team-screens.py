"""Phase 35B: Team and Driver mode, screens. Vendor app: Team screen (Invite a driver by phone or QR, members, open invitations), the link route
lelelolo-partner://team/<code>, the join offer on Home, a Driver mode shell for people who joined a Team; website page /team/<code>;
migration 0047 (invitation preview, so the accept screens and the website can show the shop name); a pure-JS QR code component."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _i18nlib import I18nPatch

p = I18nPatch("171_team-screens")

# ---------------------------------------------------------------- database
p.create("supabase/migrations/0047_team_invite_preview.sql", r"""-- 0047: Team invitation preview (Phase 35B). The accept screens (vendor app) and the website page /team/<code> show whose Team a code is for
-- before anyone signs in. Only the shop name is returned, only for an invitation that is still open and not expired; anything else gives null.
create function public.team_invite_preview(p_token text) returns jsonb
language sql stable security definer set search_path = public as $$
  select jsonb_build_object('shop_name', v.shop_name)
  from team_invites i join vendors v on v.id = i.vendor_id
  where i.token = p_token and i.status = 'open' and i.expires_at > now()
$$;

revoke all on function public.team_invite_preview(text) from public;
grant execute on function public.team_invite_preview(text) to anon, authenticated;
""")
p.replace_once("packages/db-tests/src/harness.ts",
               "  await db.exec(migration('0046_team_drivers.sql'));\n",
               "  await db.exec(migration('0046_team_drivers.sql'));\n  await db.exec(migration('0047_team_invite_preview.sql'));\n")
p.create("packages/db-tests/src/teamPreview.test.ts", r"""import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const invite = async (): Promise<{ id: string; token: string }> => {
  const t = (await as<{ t: string }>(db, ID.vendorA, 'select public.create_team_invite() as t'))[0]!.t;
  const id = (await db.query<{ id: string }>(`select id from team_invites where token = '${t}'`)).rows[0]!.id;
  return { id, token: t };
};
const preview = async (token: string) => (await as<{ r: { shop_name: string } | null }>(db, ID.vendorA, `select public.team_invite_preview('${token}') as r`))[0]!.r;

describe('Team invitation preview', () => {
  it('gives the shop name for an open invitation', async () => {
    const { token } = await invite();
    const shop = (await db.query<{ shop_name: string }>(`select shop_name from vendors where id = '${ID.vendorA}'`)).rows[0]!.shop_name;
    expect(await preview(token)).toEqual({ shop_name: shop });
  });
  it('gives null for a wrong code, a cancelled invitation and an expired one', async () => {
    expect(await preview('0123456789abcdef')).toBeNull();
    const a = await invite();
    await as(db, ID.vendorA, `select public.revoke_team_invite('${a.id}')`);
    expect(await preview(a.token)).toBeNull();
    const b = await invite();
    await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`);
    await db.exec(`update team_invites set expires_at = now() - interval '1 minute' where id = '${b.id}'`);
    expect(await preview(b.token)).toBeNull();
  });
  it('can be called before signing in', async () => {
    const r = await db.query<{ ok: boolean }>(`select has_function_privilege('anon', 'public.team_invite_preview(text)', 'execute') as ok`);
    expect(r.rows[0]!.ok).toBe(true);
  });
});
""")

# ---------------------------------------------------------------- types and API
p.replace_once("packages/types/src/team.ts",
               "/** What the vendor shows a driver: the person's name when they have one, else their phone number. */",
               """export const TeamInvitePreviewRowSchema = z.object({ shop_name: z.string() }).nullable();
/** The shop name behind an open Team invitation, or null when the code is wrong, used, cancelled or expired. */
export const toTeamInvitePreview = (row: z.infer<typeof TeamInvitePreviewRowSchema>): string | null => (row === null ? null : row.shop_name);

/** What the vendor shows a driver: the person's name when they have one, else their phone number. */""",
               done_if="TeamInvitePreviewRowSchema")
p.create("packages/types/src/teamPreview.test.ts", r"""import { describe, expect, it } from 'vitest';
import { TeamInvitePreviewRowSchema, toTeamInvitePreview } from './team';

describe('Team invitation preview', () => {
  it('reads the shop name', () => {
    expect(toTeamInvitePreview(TeamInvitePreviewRowSchema.parse({ shop_name: 'Noi Delivery' }))).toBe('Noi Delivery');
  });
  it('reads null as "not a valid invitation"', () => {
    expect(toTeamInvitePreview(TeamInvitePreviewRowSchema.parse(null))).toBeNull();
  });
  it('rejects anything else', () => {
    expect(TeamInvitePreviewRowSchema.safeParse({ name: 'x' }).success).toBe(false);
  });
});
""")
p.replace_once("packages/supabase/src/team.ts",
               "  DriverInfoRowSchema, JoinedTeamRowSchema, MyTeamRowSchema, OfferedTeamInviteRowSchema, TEAM_INVITE_TOKEN, toDriverInfoView, toJoinedTeam, toMyTeamView, toOfferedTeamInvite,",
               "  DriverInfoRowSchema, JoinedTeamRowSchema, MyTeamRowSchema, OfferedTeamInviteRowSchema, TEAM_INVITE_TOKEN, TeamInvitePreviewRowSchema, toDriverInfoView, toJoinedTeam, toMyTeamView, toOfferedTeamInvite,\n  toTeamInvitePreview,",
               done_if="TeamInvitePreviewRowSchema, toDriverInfoView")
p.replace_once("packages/supabase/src/team.ts",
               "    leave: (): Promise<ApiResult<null>> => call('leave_team'),\n",
               """    /** Anyone, signed in or not: the shop name behind an open invitation code, or null when the code is not valid (migration 0047). */
    async preview(token: string): Promise<ApiResult<string | null>> {
      if (!TEAM_INVITE_TOKEN.test(token)) return ok(null);
      const { data, error } = await client.rpc('team_invite_preview', { p_token: token });
      if (error) return failed(error);
      const parsed = TeamInvitePreviewRowSchema.safeParse(data);
      return parsed.success ? ok(toTeamInvitePreview(parsed.data)) : unexpected();
    },
    leave: (): Promise<ApiResult<null>> => call('leave_team'),
""", done_if="team_invite_preview")

# ---------------------------------------------------------------- QR code component (fixed black on white so every camera reads it, in any theme)
p.replace_once("packages/tokens/src/index.ts",
               "  toggleKnob: '#FFFFFF',\n} as const;",
               "  toggleKnob: '#FFFFFF',\n  /** A QR code is always dark on light, whatever the theme, or phone cameras cannot read it. */\n  qrInk: '#000000',\n  qrPaper: '#FFFFFF',\n} as const;",
               done_if="qrInk")
p.create("packages/ui/src/QrCode.tsx", r"""import { useMemo } from 'react';
import { View } from 'react-native';
import { create } from 'qrcode';
import { colors } from '@lelelolo/tokens';

const QUIET_MODULES = 4; // the blank border the QR standard asks for
type Run = { dark: boolean; length: number };

/** One row of the code as stretches of the same colour, so a 29 x 29 code is a few hundred small views, not thousands. */
const rowRuns = (isDark: (row: number, col: number) => boolean, total: number, row: number): Run[] => {
  const runs: Run[] = [];
  for (let col = 0; col < total; col += 1) {
    const dark = isDark(row, col);
    const last = runs[runs.length - 1];
    if (last && last.dark === dark) last.length += 1; else runs.push({ dark, length: 1 });
  }
  return runs;
};

/** A QR code drawn with plain views (no image, no native module), so it works on iPhone, Android and the web alike. */
export const QrCode = ({ value, size = 220, label }: { value: string; size?: number; label: string }) => {
  const layout = useMemo(() => {
    const modules = create(value, { errorCorrectionLevel: 'M' }).modules;
    const total = modules.size + QUIET_MODULES * 2;
    const isDark = (row: number, col: number): boolean => {
      const r = row - QUIET_MODULES;
      const c = col - QUIET_MODULES;
      return r >= 0 && c >= 0 && r < modules.size && c < modules.size && modules.get(r, c) === 1;
    };
    return { total, rows: Array.from({ length: total }, (_, row) => rowRuns(isDark, total, row)) };
  }, [value]);
  const cell = Math.max(1, Math.floor(size / layout.total));
  return (
    <View accessible accessibilityRole="image" accessibilityLabel={label} style={{ width: cell * layout.total, backgroundColor: colors.qrPaper, alignSelf: 'center' }}>
      {layout.rows.map((runs, row) => (
        <View key={row} style={{ flexDirection: 'row', height: cell }}>
          {runs.map((run, i) => <View key={i} style={{ width: run.length * cell, height: cell, backgroundColor: run.dark ? colors.qrInk : colors.qrPaper }} />)}
        </View>
      ))}
    </View>
  );
};
""")
p.replace_once("packages/ui/src/index.ts", "export * from './AutoTranslate';\n", "export * from './AutoTranslate';\nexport * from './QrCode';\n", done_if="./QrCode")
p.replace_once("packages/ui/package.json", '    "@lelelolo/types": "*"\n  },', '    "@lelelolo/types": "*",\n    "qrcode": "^1.5.4"\n  },', done_if='"qrcode"')
p.replace_once("packages/ui/package.json", '    "@types/react": "~18.3.12",', '    "@types/qrcode": "^1.5.5",\n    "@types/react": "~18.3.12",', done_if='"@types/qrcode"')

# ---------------------------------------------------------------- vendor app: state
p.create("apps/vendor/src/state/pendingTeamInvite.ts", r"""import AsyncStorage from '@react-native-async-storage/async-storage';
import { TEAM_INVITE_TOKEN } from '@lelelolo/types';

const KEY = 'vendor.pendingTeamInvite.v1';
/** Remembers a Team invitation opened from a link or QR code until the person has signed in and can tap Join Team. */
export const savePendingTeamInvite = async (token: string): Promise<boolean> => {
  if (!TEAM_INVITE_TOKEN.test(token)) return false;
  await AsyncStorage.setItem(KEY, token);
  return true;
};
export const loadPendingTeamInvite = async (): Promise<string | null> => {
  const raw = await AsyncStorage.getItem(KEY);
  return raw !== null && TEAM_INVITE_TOKEN.test(raw) ? raw : null;
};
export const clearPendingTeamInvite = async (): Promise<void> => AsyncStorage.removeItem(KEY);
""")
p.create("apps/vendor/src/state/driverMode.ts", r"""import { useEffect, useSyncExternalStore } from 'react';
import type { TeamApi } from '@lelelolo/supabase';
import type { DriverInfoView } from '@lelelolo/types';
import { useApis, useAuth } from './AuthProvider';

/**
 * Whether the signed-in person works as a driver for a vendor's Team (Driver mode). One shared value, because the shop sync, the Home screen
 * and the join offer all need it: undefined = not known yet, null = not a driver, otherwise the vendor they drive for.
 * A failed lookup counts as "not a driver" so a vendor is never locked out of their own shop.
 */
let current: DriverInfoView | null | undefined;
const listeners = new Set<() => void>();
const publish = (next: DriverInfoView | null | undefined): void => { current = next; listeners.forEach((l) => l()); };
const subscribe = (l: () => void): (() => void) => { listeners.add(l); return () => { listeners.delete(l); }; };

export const useDriverMode = (): DriverInfoView | null | undefined => useSyncExternalStore(subscribe, () => current, () => current);

/** Ask the database again (after joining or leaving a Team). */
export const refreshDriverMode = async (team: Pick<TeamApi, 'myDriverInfo'>): Promise<void> => {
  const r = await team.myDriverInfo();
  publish(r.ok ? r.data : null);
};

/** Keeps the shared value up to date while someone is signed in. Mount once (the shop sync does). */
export const useDriverModeLoader = (): void => {
  const { status } = useAuth();
  const apis = useApis();
  const signedIn = status === 'signed_in';
  useEffect(() => {
    if (!signedIn || !apis) { publish(undefined); return; }
    void refreshDriverMode(apis.team);
  }, [signedIn, apis]);
};
""")
p.replace_once("apps/vendor/src/state/ShopSync.tsx",
               "import { useApis, useAuth } from './AuthProvider';\n",
               "import { useApis, useAuth } from './AuthProvider';\nimport { useDriverMode, useDriverModeLoader } from './driverMode';\n", done_if="useDriverModeLoader")
p.replace_once("apps/vendor/src/state/ShopSync.tsx",
               "  const enabled = status === 'signed_in' && apis !== null && userId !== null;\n",
               "  useDriverModeLoader();\n  const driverMode = useDriverMode(); // null = not a driver. A driver has no shop of their own, so nothing is saved for them.\n  const enabled = status === 'signed_in' && apis !== null && userId !== null && driverMode === null;\n",
               done_if="useDriverModeLoader();")

# ---------------------------------------------------------------- vendor app: components and screens
p.create("apps/vendor/src/components/DriverHome.tsx", r"""import { useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import type { DriverInfoView } from '@lelelolo/types';
import { Button, Card, EmptyState, Screen, confirmAction } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';
import { refreshDriverMode } from '../state/driverMode';

/** Driver mode: what a person sees after joining a vendor's Team. Their jobs appear here once the vendor can Assign orders (next phase). */
export const DriverHome = ({ info }: { info: DriverInfoView }) => {
  const t = useT();
  const apis = useApis();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const shop = info.shopName.trim() === '' ? t('team.thisShop') : info.shopName;
  const leave = async () => {
    if (!apis) return;
    if (!(await confirmAction(t('driver.leaveTitle'), t('driver.leaveBody', { shop }), t('driver.leave')))) return;
    setBusy(true); setError(null);
    const r = await apis.team.leave();
    setBusy(false);
    if (r.ok) await refreshDriverMode(apis.team); else setError(r.message);
  };
  return (
    <Screen scroll title={t('driver.title')}>
      <Card><Text style={{ ...nativeText.body }}>{t('driver.worksFor', { shop })}</Text></Card>
      <EmptyState title={t('driver.noJobs')} help={t('driver.noJobsHelp', { shop })} />
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      <Button label={t('driver.leave')} variant="secondary" disabled={busy} onPress={() => { void leave(); }} />
    </Screen>
  );
};
""")
p.create("apps/vendor/src/components/TeamJoinOffer.tsx", r"""import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { Button, Card } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';
import { refreshDriverMode } from '../state/driverMode';
import { clearPendingTeamInvite, loadPendingTeamInvite } from '../state/pendingTeamInvite';

type Offer = { token: string; shopName: string };

/**
 * On Home: a Team invitation waiting for this person, from a link or QR code they opened (remembered on the phone) or one written for their phone
 * number. They choose Join Team. Nothing is joined without that tap. Lookups that fail stay quiet (no invitation is the normal case).
 */
export const TeamJoinOffer = () => {
  const t = useT();
  const apis = useApis();
  const [offers, setOffers] = useState<Offer[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!apis) return;
    const list: Offer[] = [];
    const forMe = await apis.team.invitesForMe();
    if (forMe.ok) forMe.data.forEach((o) => list.push({ token: o.token, shopName: o.shopName }));
    const pending = await loadPendingTeamInvite();
    if (pending !== null && !list.some((o) => o.token === pending)) {
      const shop = await apis.team.preview(pending);
      if (shop.ok && shop.data !== null) list.push({ token: pending, shopName: shop.data });
      else if (shop.ok) await clearPendingTeamInvite(); // used, cancelled or expired
    }
    setOffers(list);
  }, [apis]);
  useFocusEffect(useCallback(() => { void load(); }, [load]));

  const join = async (offer: Offer) => {
    if (!apis) return;
    setBusy(true); setError(null);
    const r = await apis.team.accept(offer.token);
    setBusy(false);
    if (!r.ok) { setError(r.message); return; }
    await clearPendingTeamInvite();
    await refreshDriverMode(apis.team);
  };
  const notNow = async (offer: Offer) => {
    const pending = await loadPendingTeamInvite();
    if (pending === offer.token) await clearPendingTeamInvite();
    setOffers((cur) => cur.filter((o) => o.token !== offer.token));
  };

  return (
    <>
      {offers.map((o) => (
        <Card key={o.token}>
          <Text style={{ ...nativeText.h2 }}>{t('team.offer.title', { shop: o.shopName.trim() === '' ? t('team.thisShop') : o.shopName })}</Text>
          <Text style={{ ...nativeText.bodyMuted }}>{t('team.offer.help')}</Text>
          <Button label={t('team.offer.join')} disabled={busy} onPress={() => { void join(o); }} />
          <Button label={t('team.offer.notNow')} variant="secondary" disabled={busy} onPress={() => { void notNow(o); }} />
        </Card>
      ))}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
    </>
  );
};
""")
p.create("apps/vendor/app/team/[token].tsx", r"""import { useEffect, useState } from 'react';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { TEAM_INVITE_TOKEN } from '@lelelolo/types';
import { EmptyState, Screen } from '@lelelolo/ui';
import { useApis, useAuth } from '../../src/state/AuthProvider';
import { savePendingTeamInvite } from '../../src/state/pendingTeamInvite';

/** Opened from a Team invitation link or QR code (lelelolo-partner://team/<code>). The code is remembered; the person signs in and taps Join Team on Home. */
export default function TeamInviteLink() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const { token } = useLocalSearchParams<{ token?: string }>();
  const [saved, setSaved] = useState<boolean | null>(null);
  const [shop, setShop] = useState<string | null>(null);
  useEffect(() => {
    if (!token || !TEAM_INVITE_TOKEN.test(token)) { setSaved(false); return; }
    void savePendingTeamInvite(token).then(setSaved).catch(() => setSaved(false));
    if (apis) void apis.team.preview(token).then((r) => { if (r.ok && r.data !== null && r.data.trim() !== '') setShop(r.data); });
  }, [token, apis]);
  const signedIn = status === 'signed_in';
  return (
    <Screen>
      {saved === false
        ? <EmptyState title={t('invite.partner.badTitle')} help={t('invite.partner.badHelp')} actionLabel={t('invite.partner.home')} onAction={() => router.replace('/')} />
        : <EmptyState
            title={t('team.link.title')}
            help={shop !== null ? t('team.link.helpShop', { shop }) : t('team.link.help')}
            actionLabel={t(signedIn ? 'invite.partner.home' : 'common.signIn')}
            onAction={() => router.replace(signedIn ? '/' : '/sign-in')}
          />}
    </Screen>
  );
}
""")
p.create("apps/vendor/app/team.tsx", r"""import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Share, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { partnerAppTeamUrl, teamInviteLink, teamMemberLabel, teamPhoneProblem, type MyTeamView } from '@lelelolo/types';
import { Button, Card, QrCode, Screen, SectionHeader, TextField, confirmAction } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';

const WEB_URL = process.env.EXPO_PUBLIC_WEB_URL;
/** What the QR code and the shared message carry: the website page when the web address is set (a phone camera opens it), else the app link. */
const linkFor = (token: string): string => (WEB_URL ? teamInviteLink(WEB_URL, token) : partnerAppTeamUrl(token));

/** The vendor's Team (Pro): Invite a driver by phone number or QR code, the drivers who joined, and the invitations still open. */
export default function Team() {
  const t = useT();
  const apis = useApis();
  const [team, setTeam] = useState<MyTeamView | null>(null);
  const [phone, setPhone] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [shownToken, setShownToken] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!apis) return;
    const r = await apis.team.myTeam();
    if (r.ok) { setTeam(r.data); setError(null); } else { setTeam({ members: [], invites: [] }); setError(r.message); }
  }, [apis]);
  useFocusEffect(useCallback(() => { void load(); }, [load]));

  const phoneBad = teamPhoneProblem(phone);
  const invite = async () => {
    if (!apis) return;
    setBusy(true); setError(null); setMessage(null);
    const r = await apis.team.createInvite(phone);
    setBusy(false);
    if (!r.ok) { setError(r.message); return; }
    setPhone(''); setShownToken(r.data); setMessage(t('team.inviteMade'));
    await load();
  };
  const remove = async (driverId: string, name: string) => {
    if (!apis || !(await confirmAction(t('team.removeTitle'), t('team.removeBody', { name }), t('team.remove')))) return;
    setBusy(true); setError(null); setMessage(null);
    const r = await apis.team.removeMember(driverId);
    setBusy(false);
    if (r.ok) { setMessage(t('team.removed')); await load(); } else setError(r.message);
  };
  const cancel = async (inviteId: string) => {
    if (!apis) return;
    setBusy(true); setError(null); setMessage(null);
    const r = await apis.team.revokeInvite(inviteId);
    setBusy(false);
    if (r.ok) { setMessage(t('team.cancelled')); setShownToken(null); await load(); } else setError(r.message);
  };

  return (
    <Screen scroll>
      <Text style={{ ...nativeText.caption }}>{t('team.hint')}</Text>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {message ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.bodyMuted }}>{message}</Text> : null}
      <Card>
        <TextField label={t('team.phoneLabel')} value={phone} onChangeText={setPhone} keyboardType="phone-pad" error={phoneBad ? t('team.phoneBad') : undefined} />
        <Text style={{ ...nativeText.caption }}>{t('team.phoneHelp')}</Text>
        <Button label={t('team.invite')} disabled={busy || phoneBad || apis === null} onPress={() => { void invite(); }} />
      </Card>

      <SectionHeader title={t('team.invites')} />
      {team === null ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {team && team.invites.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('team.noInvites')}</Text> : null}
      {(team?.invites ?? []).map((i) => (
        <Card key={i.id}>
          <Text style={{ ...nativeText.h2 }}>{i.phone ?? t('team.qrInvite')}</Text>
          <Text style={{ ...nativeText.caption }}>{t('team.expires', { date: new Date(i.expiresAt).toLocaleDateString() })}</Text>
          {shownToken === i.token ? (
            <View style={{ gap: spacing.sm }}>
              <QrCode value={linkFor(i.token)} label={t('team.qrInvite')} />
              <Text style={{ ...nativeText.caption }}>{t('team.qrHelp')}</Text>
            </View>
          ) : null}
          <Button label={shownToken === i.token ? t('team.hideQr') : t('team.showQr')} variant="secondary" onPress={() => setShownToken(shownToken === i.token ? null : i.token)} />
          <Button label={t('team.share')} variant="secondary" onPress={() => { void Share.share({ message: t('team.shareMessage', { link: linkFor(i.token) }) }); }} />
          <Button label={t('team.cancelInvite')} variant="secondary" disabled={busy} onPress={() => { void cancel(i.id); }} />
        </Card>
      ))}

      <SectionHeader title={t('team.members')} />
      {team && team.members.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('team.noMembers')}</Text> : null}
      {(team?.members ?? []).map((m) => (
        <Card key={m.driverId}>
          <Text style={{ ...nativeText.h2 }}>{teamMemberLabel(m)}</Text>
          <Button label={t('team.remove')} variant="secondary" disabled={busy} onPress={() => { void remove(m.driverId, teamMemberLabel(m)); }} />
        </Card>
      ))}
    </Screen>
  );
}
""")
p.replace_once("apps/vendor/app/_layout.tsx",
               """<Stack.Screen name="invite/[token]" options={{ title: t('invite.partner.title') }} />""",
               """<Stack.Screen name="invite/[token]" options={{ title: t('invite.partner.title') }} />
          <Stack.Screen name="team" options={{ title: t('team.title') }} />
          <Stack.Screen name="team/[token]" options={{ title: t('team.title') }} />""", done_if='name="team"')
p.replace_once("apps/vendor/app/(tabs)/account.tsx",
               """<MenuRow icon="people-outline" label={t('cust.title')} onPress={() => router.push('/customers')} />""",
               """<MenuRow icon="people-outline" label={t('cust.title')} onPress={() => router.push('/customers')} />
        <MenuRow icon="car-outline" label={t('team.title')} onPress={() => router.push('/team')} />""", done_if="router.push('/team')")
H = "apps/vendor/app/(tabs)/index.tsx"
p.replace_once(H, "import { VendorWidgetView } from '../../src/home/VendorWidgets';\n",
               "import { DriverHome } from '../../src/components/DriverHome';\nimport { TeamJoinOffer } from '../../src/components/TeamJoinOffer';\nimport { VendorWidgetView } from '../../src/home/VendorWidgets';\n", done_if="TeamJoinOffer }")
p.replace_once(H, "import { useVendor } from '../../src/state/VendorProvider';\n",
               "import { useDriverMode } from '../../src/state/driverMode';\nimport { useVendor } from '../../src/state/VendorProvider';\n", done_if="useDriverMode }")
p.replace_once(H, "  const { state, sync } = useVendor();\n", "  const { state, sync } = useVendor();\n  const driver = useDriverMode();\n", done_if="useDriverMode();")
p.replace_once(H, """  if (status === 'signed_out') return <Redirect href="/sign-in" />;\n""",
               """  if (status === 'signed_out') return <Redirect href="/sign-in" />;\n  if (driver) return <DriverHome info={driver} />;\n""", done_if="<DriverHome info")
p.replace_once(H, "{status === 'unconfigured' ? <Card><Text style={{ ...nativeText.body }}>{t('vh.unconfigured')}</Text></Card> : null}",
               "{status === 'unconfigured' ? <Card><Text style={{ ...nativeText.body }}>{t('vh.unconfigured')}</Text></Card> : null}\n        {status === 'signed_in' ? <TeamJoinOffer /> : null}", done_if="<TeamJoinOffer />")

# ---------------------------------------------------------------- website page (English only, like the rest of the website)
p.create("apps/web/src/app/team/[token]/page.tsx", r"""'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { TEAM_INVITE_TOKEN, TeamInvitePreviewRowSchema, partnerAppTeamUrl, toTeamInvitePreview } from '@lelelolo/types';
import { getClient } from '../../../lib/supabase';
import { H1, Muted, Notice, Stack, Button, Row } from '../../../components/ui';

/** What a person sees after scanning a Team invitation QR code with the phone camera. No sign-in. Opens the partner app, where they tap Join Team. */
export default function TeamInvitePage() {
  const { token } = useParams<{ token: string }>();
  const [shop, setShop] = useState<string | null | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const client = getClient();
    if (!TEAM_INVITE_TOKEN.test(token)) { setShop(null); return; }
    if (!client) { setError('This website is not connected to the database yet.'); return; }
    void client.rpc('team_invite_preview', { p_token: token }).then(({ data, error: e }) => {
      const parsed = e ? null : TeamInvitePreviewRowSchema.safeParse(data);
      if (!parsed || !parsed.success) { setError('The invitation could not be loaded. Please try again later.'); return; }
      setShop(toTeamInvitePreview(parsed.data));
    });
  }, [token]);

  if (error) return <Notice kind="error">{error}</Notice>;
  if (shop === undefined) return <Muted>Loading…</Muted>;
  if (shop === null) return <Notice kind="error">This invitation is not valid any more. Ask the person who sent it for a new one.</Notice>;
  return (
    <Stack>
      <H1>{shop.trim() === '' ? 'You are invited to join a Team' : `${shop} invites you to join its Team`}</H1>
      <Muted>Open the partner app, sign in with your phone number, then tap Join Team on the home screen. You will work as a driver for this shop.</Muted>
      <Row>
        <a href={partnerAppTeamUrl(token)}><Button label="Open the partner app" /></a>
      </Row>
      <Muted>No app yet? Install the lelelolo partner app from your app store, then open this page again.</Muted>
    </Stack>
  );
}
""")

# ---------------------------------------------------------------- texts (English and Thai)
T = [
 ('team.title', 'Team', 'ทีม'),
 ('team.hint', 'Invite your drivers here. They sign in to this app with their own phone and join your Team. Team is a Pro tool.', 'เชิญคนขับของคุณที่นี่ พวกเขาเข้าสู่ระบบแอปนี้ด้วยโทรศัพท์ของตัวเองและเข้าร่วมทีมของคุณ ทีมเป็นเครื่องมือของ Pro'),
 ('team.invite', 'Invite a driver', 'เชิญคนขับ'),
 ('team.phoneLabel', 'Driver phone number (optional)', 'เบอร์โทรของคนขับ (ไม่บังคับ)'),
 ('team.phoneHelp', 'Leave it empty to make a QR code the driver scans.', 'เว้นว่างไว้เพื่อสร้างคิวอาร์โค้ดให้คนขับสแกน'),
 ('team.phoneBad', 'Enter a phone number with 8 to 15 digits, or leave it empty.', 'กรอกเบอร์โทร 8 ถึง 15 หลัก หรือเว้นว่างไว้'),
 ('team.members', 'Drivers on your Team', 'คนขับในทีมของคุณ'),
 ('team.noMembers', 'No drivers yet. Invite your first driver above.', 'ยังไม่มีคนขับ เชิญคนขับคนแรกด้านบน'),
 ('team.remove', 'Remove', 'นำออก'),
 ('team.removeTitle', 'Remove this driver?', 'นำคนขับคนนี้ออกจากทีม?'),
 ('team.removeBody', '{{name}} will no longer see your jobs. They can join a Team again with a new invitation.', '{{name}} จะไม่เห็นงานของคุณอีก และเข้าร่วมทีมได้อีกด้วยคำเชิญใหม่'),
 ('team.invites', 'Open invitations', 'คำเชิญที่ยังเปิดอยู่'),
 ('team.noInvites', 'No open invitations.', 'ไม่มีคำเชิญที่เปิดอยู่'),
 ('team.qrInvite', 'QR invitation', 'คำเชิญแบบคิวอาร์'),
 ('team.expires', 'Valid until {{date}}', 'ใช้ได้ถึง {{date}}'),
 ('team.showQr', 'Show QR code', 'แสดงคิวอาร์โค้ด'),
 ('team.hideQr', 'Hide QR code', 'ซ่อนคิวอาร์โค้ด'),
 ('team.share', 'Share link', 'แชร์ลิงก์'),
 ('team.shareMessage', 'Join my Team on lelelolo: {{link}}', 'เข้าร่วมทีมของฉันบน lelelolo: {{link}}'),
 ('team.cancelInvite', 'Cancel invitation', 'ยกเลิกคำเชิญ'),
 ('team.qrHelp', 'The driver scans this with the phone camera, installs the partner app if needed, signs in and taps Join Team.', 'คนขับสแกนด้วยกล้องโทรศัพท์ ติดตั้งแอปพาร์ทเนอร์หากยังไม่มี เข้าสู่ระบบ แล้วแตะเข้าร่วมทีม'),
 ('team.inviteMade', 'Invitation created.', 'สร้างคำเชิญแล้ว'),
 ('team.removed', 'Driver removed.', 'นำคนขับออกแล้ว'),
 ('team.cancelled', 'Invitation cancelled.', 'ยกเลิกคำเชิญแล้ว'),
 ('team.thisShop', 'this shop', 'ร้านนี้'),
 ('team.offer.title', 'Join the Team of {{shop}}', 'เข้าร่วมทีมของ {{shop}}'),
 ('team.offer.help', 'You will work as a driver for this shop. You can leave the Team at any time.', 'คุณจะทำงานเป็นคนขับให้ร้านนี้ และออกจากทีมได้ทุกเมื่อ'),
 ('team.offer.join', 'Join Team', 'เข้าร่วมทีม'),
 ('team.offer.notNow', 'Not now', 'ไว้ก่อน'),
 ('team.link.title', 'You are invited to join a Team', 'คุณได้รับเชิญให้เข้าร่วมทีม'),
 ('team.link.helpShop', '{{shop}} invites you to work as a driver. Sign in with your phone number, then tap Join Team on the home screen.', '{{shop}} เชิญคุณทำงานเป็นคนขับ เข้าสู่ระบบด้วยเบอร์โทรของคุณ แล้วแตะเข้าร่วมทีมที่หน้าหลัก'),
 ('team.link.help', 'Sign in with your phone number, then tap Join Team on the home screen.', 'เข้าสู่ระบบด้วยเบอร์โทรของคุณ แล้วแตะเข้าร่วมทีมที่หน้าหลัก'),
 ('driver.title', 'Driver mode', 'โหมดคนขับ'),
 ('driver.worksFor', 'You work as a driver for {{shop}}.', 'คุณทำงานเป็นคนขับให้ {{shop}}'),
 ('driver.noJobs', 'No jobs assigned to you yet', 'ยังไม่มีงานที่มอบหมายให้คุณ'),
 ('driver.noJobsHelp', 'When {{shop}} assigns you a job, it will appear here.', 'เมื่อ {{shop}} มอบหมายงานให้คุณ งานจะแสดงที่นี่'),
 ('driver.leave', 'Leave Team', 'ออกจากทีม'),
 ('driver.leaveTitle', 'Leave this Team?', 'ออกจากทีมนี้?'),
 ('driver.leaveBody', 'You will stop working as a driver for {{shop}}. You can join a Team again with a new invitation.', 'คุณจะไม่ได้เป็นคนขับให้ {{shop}} อีก และเข้าร่วมทีมได้อีกด้วยคำเชิญใหม่'),
]
for k, e, th in T:
    p.add(k, e, th)

# ---------------------------------------------------------------- docs
p.replace_once("docs/MASTER_PLAN.md",
               "| **Help Centre**, **Safety Centre**, **Favourites**, **Saved places**, **Payment methods**, **Settings** | Account tab entries | Interface rule |\n",
               "| **Help Centre**, **Safety Centre**, **Favourites**, **Saved places**, **Payment methods**, **Settings** | Account tab entries | Interface rule |\n"
               "| **Team**, **Driver mode**, **Invite a driver**, **Assign** | Vendor app: the vendor's own drivers (Account tab entry and screen), what a driver sees, the invite button, the order button | Vendor row (line 45) and Release 1.5 \"Vendor's own drivers and team\" (line 234). Approved by the user 2026-12-15 |\n"
               "| **Join Team**, **Leave Team** | Buttons a driver taps to accept an invitation or to leave | PROPOSED 2026-12-15 (35B), waiting for the user's yes |\n",
               done_if="**Driver mode**")
p.replace_once("docs/STATUS.md",
               "- Phase 35A (2026-12-15):",
               "- Phase 35B (2026-12-15): Team and Driver mode, screens (migration 0047, not yet applied to TEST): vendor app `Team` screen (Account tab; **Invite a driver** by phone or QR, drivers on the Team with Remove, open invitations with Show QR code, Share link and Cancel invitation), route `lelelolo-partner://team/<code>`, a join offer on Home with **Join Team** (from a phone-number invitation or a remembered link; nothing is joined without the tap), **Driver mode** shell (shop name, no jobs yet, **Leave Team**; the shop sync is switched off for drivers), website page `/team/<code>`, `QrCode` component in packages/ui (pure JS, new dependency `qrcode`: run `npm install`), function `team_invite_preview` (shop name for an open invitation, callable before sign-in). Not verified on a real phone. NOT built yet: assigning orders (Phase 36), Master **Drivers** page (Phase 37), a push to the vendor when a driver joins, remembering a link through app install (Phase 34). **Join Team** and **Leave Team** are proposed names waiting for the user's yes.\n"
               "- Phase 35A (2026-12-15):", done_if="Phase 35B (2026-12-15)")
p.replace_once("readme.txt",
               "  == Unreleased (goes into the next major push) ==\n",
               "  == Unreleased (goes into the next major push) ==\n"
               "  2026-12-15  Phase 35B (migration 0047): Team and Driver mode screens. Vendor app: Team screen (Invite a driver by phone number or QR code, drivers on the Team, open invitations with QR code, share and cancel), invitation link lelelolo-partner://team/<code>, join offer on Home (Join Team), Driver mode shell with Leave Team; website page /team/<code>; QR code component (new dependency qrcode, run npm install); invitation preview function for the accept screens. Assigning orders comes next (Phase 36).\n",
               done_if="Phase 35B (migration 0047)")
p.finish()
