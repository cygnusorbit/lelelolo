#!/usr/bin/env python3
"""
Patch 2026-12-10_10_review-fixes-and-docs
Review fixes (live categories keep the Request now flag, camera cancel, master franchise picker, request countdown) and docs/changelog for Phases 3b, 5 and 6.

Run: python3 ~/Desktop/lelelolo/.patch-backups/2026-12-10_10_review-fixes-and-docs.py   (other location: LELELOLO_ROOT=/path python3 <file>)
Safe: every edit target must be found EXACTLY once, new files are never overwritten, files are backed up first,
nothing is written unless every check passes, and re-running after success does nothing.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("2026-12-10_10_review-fixes-and-docs")

p.replace_once("readme.txt", r'''Design doc: docs/MASTER_PLAN.md (master copy; the claude.ai Project doc design/nearby-services-marketplace-design.md is a synced copy)
Live status: docs/STATUS.md. Claude Code loads CLAUDE.md + both docs automatically each session. Check with: npm run docs:check
Stack: Expo (customer + vendor apps), Supabase (Postgres, RLS), Next.js admin (not started), TypeScript monorepo (npm workspaces + Turborepo).

LAYOUT
  apps/customer      Customer app (Expo Router)
  apps/vendor        Vendor/partner app, driver mode lives here later (Expo Router)
  packages/tokens    Design tokens (colours, spacing, fonts). Never hard-code these elsewhere.
  packages/types     Zod schemas + pure business rules (order state machine, privacy rounding, availability, rewards)
''', r'''Design doc: docs/MASTER_PLAN.md (master copy; the claude.ai Project doc design/nearby-services-marketplace-design.md is a synced copy)
Live status: docs/STATUS.md. Claude Code loads CLAUDE.md + both docs automatically each session. Check with: npm run docs:check
Stack: Expo (customer + vendor apps), Supabase (Postgres, RLS), Next.js website (admin and franchise dashboard), TypeScript monorepo (npm workspaces + Turborepo).

LAYOUT
  apps/customer      Customer app (Expo Router)
  apps/vendor        Vendor/partner app, driver mode lives here later (Expo Router)
  apps/web           Website (Next.js): sign-in, franchise dashboard, Master admin (needs apps/web/.env.local)
  packages/tokens    Design tokens (colours, spacing, fonts). Never hard-code these elsewhere.
  packages/types     Zod schemas + pure business rules (order state machine, privacy rounding, availability, rewards)
''')
p.replace_once("readme.txt", r'''  npm test
  npm --workspace @lelelolo/customer run dev

RULES
''', r'''  npm test
  npm --workspace @lelelolo/customer run dev
  npm --workspace @lelelolo/web run dev        (website; copy apps/web/.env.example to apps/web/.env.local first)

TRYING IT AGAINST SUPABASE (TEST project only)
  1. Run supabase/migrations 0001 to 0007 in order (0002 needs PostGIS).
  2. Insert one franchise (is_master false, for example "Bangkok") and, after signing in once with your phone, set your own profile to role 'master' in the SQL editor.
  3. On the website: Franchises and staff -> add franchise staff; Categories -> check "Request now" on urgent services; Rewards -> Set up coins, then add rules.
  4. In the vendor app: fill the shop and press "Send for approval"; approve it on the website (franchise dashboard).
  5. Idle providers are set offline by function app.expire_idle_vendors(minutes). Migration 0006 schedules it with pg_cron if the extension exists; otherwise schedule it yourself (every minute, for example 20).

RULES
''')
p.replace_once("readme.txt", r'''
CHANGELOG
  == 0.0.2 (released 2026-12-10) ==
  2026-12-10  Phase 4: orders with server-computed locked price, time-slot booking (no double booking), extra charges the customer approves, chat; customer and vendor order screens; phone sign-in for both apps; sign-up profile trigger; tenant-isolation hardening (migrations 0003, 0004); 59 database security tests.
''', r'''
CHANGELOG
  == Unreleased (goes into the next major push) ==
  2026-12-10  Phase 3b: vendor shop, category, offers and weekly hours sync to Supabase (migration 0005): approval states, one-call save, shop photo bucket, first categories seeded; vendor app autosaves and shows approval.
  2026-12-10  Phase 5: Request now (offers with price and arrival time, radius widens, 10 minute expiry), live tracking between "On my way" and "Arrived", proof/before/after order photos counted by the database, chat photos, idle-provider expiry (migration 0006); customer and vendor screens; 22 more database tests.
  2026-12-10  Phase 6: website apps/web (sign-in, franchise dashboard with provider approval, Master admin for franchises and staff, categories, reward rules, fee plans, affiliates); migration 0007 (coin rewards, affiliates with approval, pending/approved/paid commissions, dashboard numbers); 14 more database tests.
  2026-12-10  Fixes found in review: live categories now keep the Request now flag; camera cancel no longer opens the gallery; vendor app.json now declares the location plugin; one shared money parser in packages/types.
  == 0.0.2 (released 2026-12-10) ==
  2026-12-10  Phase 4: orders with server-computed locked price, time-slot booking (no double booking), extra charges the customer approves, chat; customer and vendor order screens; phone sign-in for both apps; sign-up profile trigger; tenant-isolation hardening (migrations 0003, 0004); 59 database security tests.
''')

p.replace_once("apps/customer/app/chat/[id].tsx", r'''import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { ChatThread } from '@lelelolo/ui';
import { pickFromLibrary, takePhoto } from '../../src/state/device';
import { useChat } from '../../src/state/session';

''', r'''import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { ChatThread } from '@lelelolo/ui';
import { choosePhoto } from '../../src/state/device';
import { useChat } from '../../src/state/session';

''')
p.replace_once("apps/customer/app/chat/[id].tsx", r'''    <View style={{ flex: 1, backgroundColor: colors.background }}>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body, padding: spacing.lg }}>{error}</Text> : null}
      <ChatThread messages={messages} myUserId={userId} onSend={send} pickPhoto={async () => (await takePhoto()) ?? (await pickFromLibrary())} onSendPhoto={sendPhoto} photoUrl={photoUrl} />
    </View>
  );
''', r'''    <View style={{ flex: 1, backgroundColor: colors.background }}>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body, padding: spacing.lg }}>{error}</Text> : null}
      <ChatThread messages={messages} myUserId={userId} onSend={send} pickPhoto={choosePhoto} onSendPhoto={sendPhoto} photoUrl={photoUrl} />
    </View>
  );
''')

p.replace_once("apps/customer/src/state/device.ts", r'''import * as Location from 'expo-location';

/** Asks permission, then opens the camera. Resolves to the picture's uri, or null when cancelled or not allowed. */
export const takePhoto = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestCameraPermissionsAsync();
  if (!perm.granted) return null;
  const res = await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.7 });
  return res.canceled ? null : res.assets?.[0]?.uri ?? null;
};

export const pickFromLibrary = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!perm.granted) return null;
''', r'''import * as Location from 'expo-location';

/** Opens the camera. When camera access is not allowed it falls back to the photo library. Null when the person cancels. */
export const choosePhoto = async (): Promise<string | null> => {
  const cam = await ImagePicker.requestCameraPermissionsAsync();
  if (cam.granted) {
    const res = await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.7 });
    return res.canceled ? null : res.assets?.[0]?.uri ?? null;
  }
  return pickFromLibrary();
};

const pickFromLibrary = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!perm.granted) return null;
''')

p.replace_once("apps/vendor/app/requests.tsx", r'''import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
''', r'''import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
''')
p.replace_once("apps/vendor/app/requests.tsx", r'''  const canAnswer = state.online && state.approval === 'approved';
  const { requests, error, reload } = useOpenRequests(canAnswer);
  const nowMs = Date.now();

  return (
''', r'''  const canAnswer = state.online && state.approval === 'approved';
  const { requests, error, reload } = useOpenRequests(canAnswer);
  const [nowMs, setNowMs] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);

  return (
''')

p.replace_once("apps/vendor/app/chat/[id].tsx", r'''import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { ChatThread } from '@lelelolo/ui';
import { pickFromLibrary, takePhoto } from '../../src/state/device';
import { useChat } from '../../src/state/AuthProvider';

''', r'''import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { ChatThread } from '@lelelolo/ui';
import { choosePhoto } from '../../src/state/device';
import { useChat } from '../../src/state/AuthProvider';

''')
p.replace_once("apps/vendor/app/chat/[id].tsx", r'''    <View style={{ flex: 1, backgroundColor: colors.background }}>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body, padding: spacing.lg }}>{error}</Text> : null}
      <ChatThread messages={messages} myUserId={userId} onSend={send} pickPhoto={async () => (await takePhoto()) ?? (await pickFromLibrary())} onSendPhoto={sendPhoto} photoUrl={photoUrl} />
    </View>
  );
''', r'''    <View style={{ flex: 1, backgroundColor: colors.background }}>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body, padding: spacing.lg }}>{error}</Text> : null}
      <ChatThread messages={messages} myUserId={userId} onSend={send} pickPhoto={choosePhoto} onSendPhoto={sendPhoto} photoUrl={photoUrl} />
    </View>
  );
''')

p.replace_once("apps/vendor/app/orders/[id].tsx", r'''import { Button, Card, OrderDetailView, PhotoGrid, Screen, TextField, confirmAction } from '@lelelolo/ui';
import { bahtToMinor } from '@lelelolo/vendor-core';
import { currentPosition, pickFromLibrary, takePhoto } from '../../src/state/device';
import { useApis, useOrderDetail, useOrderPhotos } from '../../src/state/AuthProvider';
import { useLiveShare } from '../../src/state/useLiveShare';
''', r'''import { Button, Card, OrderDetailView, PhotoGrid, Screen, TextField, confirmAction } from '@lelelolo/ui';
import { bahtToMinor } from '@lelelolo/vendor-core';
import { choosePhoto, currentPosition } from '../../src/state/device';
import { useApis, useOrderDetail, useOrderPhotos } from '../../src/state/AuthProvider';
import { useLiveShare } from '../../src/state/useLiveShare';
''')
p.replace_once("apps/vendor/app/orders/[id].tsx", r'''    if (!apis || uploading) return;
    setUploading(true); setProblem(null);
    const uri = (await takePhoto()) ?? (await pickFromLibrary());
    if (!uri) { setUploading(false); setProblem('No photo was added. Allow the camera or photos, then try again'); return; }
    const here = await currentPosition();
    const r = await apis.photos.uploadOrderPhoto(order.id, kind, uri, here);
''', r'''    if (!apis || uploading) return;
    setUploading(true); setProblem(null);
    const uri = await choosePhoto();
    if (!uri) { setUploading(false); setProblem('No photo was added'); return; }
    const here = await currentPosition();
    const r = await apis.photos.uploadOrderPhoto(order.id, kind, uri, here);
''')

p.replace_once("apps/vendor/src/state/device.ts", r'''import * as Location from 'expo-location';

/** Asks permission, then opens the camera. Resolves to the picture's uri, or null when cancelled or not allowed. */
export const takePhoto = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestCameraPermissionsAsync();
  if (!perm.granted) return null;
  const res = await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.7 });
  return res.canceled ? null : res.assets?.[0]?.uri ?? null;
};

export const pickFromLibrary = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!perm.granted) return null;
''', r'''import * as Location from 'expo-location';

/** Opens the camera. When camera access is not allowed it falls back to the photo library. Null when the person cancels. */
export const choosePhoto = async (): Promise<string | null> => {
  const cam = await ImagePicker.requestCameraPermissionsAsync();
  if (cam.granted) {
    const res = await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.7 });
    return res.canceled ? null : res.assets?.[0]?.uri ?? null;
  }
  return pickFromLibrary();
};

const pickFromLibrary = async (): Promise<string | null> => {
  const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!perm.granted) return null;
''')

p.replace_once("apps/web/src/app/franchise/page.tsx", r'''import { useSession } from '../../lib/useSession';

type Franchise = { id: string; name: string };

/** Lean franchise dashboard: numbers and provider approval. Staff see their own franchise; the master can pick one. */
''', r'''import { useSession } from '../../lib/useSession';

type Franchise = { id: string; name: string; is_master: boolean };

/** Lean franchise dashboard: numbers and provider approval. Staff see their own franchise; the master can pick one. */
''')
p.replace_once("apps/web/src/app/franchise/page.tsx", r'''  const role = session.status === 'signed_in' ? session.profile?.role : null;
  const own = session.status === 'signed_in' ? session.profile?.franchise_id ?? null : null;
  const list = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name').order('name') : { data: null, error: { message: 'not connected' } }), role === 'master');
  const [picked, setPicked] = useState<string>('');
  const franchiseId = role === 'master' ? (picked || list.data?.find((f) => !!f.id)?.id || null) : own;

  return (
    <Shell area="franchise" title="My franchise">
      {role === 'master' ? <Select label="Franchise" value={franchiseId ?? ''} onChange={setPicked} options={(list.data ?? []).map((f) => ({ value: f.id, label: f.name }))} /> : null}
      {franchiseId ? (
        <>
''', r'''  const role = session.status === 'signed_in' ? session.profile?.role : null;
  const own = session.status === 'signed_in' ? session.profile?.franchise_id ?? null : null;
  const list = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name, is_master').order('name') : { data: null, error: { message: 'not connected' } }), role === 'master');
  const [picked, setPicked] = useState<string>('');
  const franchiseId = role === 'master' ? (picked || list.data?.find((f) => !f.is_master)?.id || null) : own;

  return (
    <Shell area="franchise" title="My franchise">
      {role === 'master' ? <Select label="Franchise" value={franchiseId ?? ''} onChange={setPicked} options={(list.data ?? []).filter((f) => !f.is_master).map((f) => ({ value: f.id, label: f.name }))} /> : null}
      {franchiseId ? (
        <>
''')

p.replace_once("docs/MASTER_PLAN.md", r'''
## 15. Build status (2026-12-10)
Code lives in the monorepo `~/Desktop/lelelolo` (apps: `customer`, `vendor`; packages: `tokens`, `types`, `ui`, `discovery`, `vendor-core`, `supabase`, `db-tests`; SQL in `supabase/migrations`). The website (Next.js) is not started.

| Phase | What | Status |
''', r'''
## 15. Build status (2026-12-10)
Code lives in the monorepo `~/Desktop/lelelolo` (apps: `customer`, `vendor`; packages: `tokens`, `types`, `ui`, `discovery`, `vendor-core`, `supabase`, `db-tests`; SQL in `supabase/migrations`). The website (Next.js) lives in `apps/web`.

| Phase | What | Status |
''')
p.replace_once("docs/MASTER_PLAN.md", r'''| 3 | Vendor app: phone-code sign-in, profile with required photo, catalog, weekly hours, online switch with approval and auto-offline | Done; screens never run on a phone; "send for approval" is local only |
| 4 | Orders, time-slot booking, price lock, chat (4a database and rules, 4b order screens, 4c chat) | Built and tested in an in-process database (59 security tests); screens typecheck but never ran on a phone; nothing run against a live Supabase project |
| 5 | Request now, live tracking, proof of delivery | Not started |
| 6 | Website: Master admin, franchise dashboard, rewards, affiliates | Not started |

Phase 4 notes: orders are created only by the database function `place_order` (the app sends offer ids and quantities, never a price); the price is locked at creation; booking slots cannot overlap per vendor; extra charges need the customer's approval; chat is limited to the two people in an order or a pre-order conversation. Migrations `0003` (orders, booking, chat) and `0004` (sign-up profiles, tenant-isolation hardening). The vendor shop is not yet synced to Supabase (next: Phase 3b).

Not yet verified: anything on a real phone, the PostGIS functions, the real SMS provider, and any connection to a live Supabase project. Keys for Supabase (test project), Google Maps and the SMS provider are still needed.
''', r'''| 3 | Vendor app: phone-code sign-in, profile with required photo, catalog, weekly hours, online switch with approval and auto-offline | Done; screens never run on a phone; "send for approval" is local only |
| 4 | Orders, time-slot booking, price lock, chat (4a database and rules, 4b order screens, 4c chat) | Built and tested in an in-process database (59 security tests); screens typecheck but never ran on a phone; nothing run against a live Supabase project |
| 3b | Vendor shop, category, offers and hours sync to Supabase (migration 0005); approval states; shop photo bucket | Built and tested (15 database tests, 12 API tests); screens never ran on a phone |
| 5 | Request now (offers, choose, widening radius), live tracking, proof/before/after photos, chat photos, idle-provider expiry (migration 0006) | Built and tested in the in-process database (22 tests); screens typecheck but never ran on a phone; foreground location only |
| 6 | Website (apps/web, Next.js): sign-in, franchise dashboard with provider approval, Master admin (franchises and staff, categories, rewards, fee plans, affiliates); migration 0007 | Built, builds and typechecks, 14 database tests; never opened against a live Supabase project |

Phase 4 notes: orders are created only by the database function `place_order` (the app sends offer ids and quantities, never a price); the price is locked at creation; booking slots cannot overlap per vendor; extra charges need the customer's approval; chat is limited to the two people in an order or a pre-order conversation. Migrations `0003` (orders, booking, chat) and `0004` (sign-up profiles, tenant-isolation hardening). 

Phase 3b/5/6 notes: a provider's shop is saved to Supabase automatically and sent for approval from the app; approval is by franchise staff or Master on the website. **Request now:** customers pick an instant category, providers within 3 km (then 5 km after 2 minutes, then 10 km after 4 minutes) see only a rounded area and answer with a price and arrival time; the customer picks one and an accepted order is created at that price; requests expire after 10 minutes. **Tracking:** the provider's phone shares its position only between "On my way" and "Arrived" while the app is open (foreground only); the database deletes it on arrival. **Photos:** proof/before/after photos are added only by the provider after arriving; "Done" needs at least one proof photo counted by the database; chat photos live in a private bucket. **Rewards and affiliates (migration 0007):** coins are given by Master-set rules when an order is done; affiliates apply, Master approves them and sets a rate (0-20%); providers sign up with a code before their shop is approved; commission = a recorded subscription payment x rate, pending then approved then paid (paid outside the app). No subscription payments exist yet, so Master records them by hand in the website.


Not yet verified: anything on a real phone, the PostGIS functions, the real SMS provider, and any connection to a live Supabase project. Keys for Supabase (test project), Google Maps and the SMS provider are still needed.
''')

p.replace_once("docs/STATUS.md", r'''
## Current position
- Build phases 0-4 are built (see table). Phase 4 is NOT yet released: it goes out as version 0.0.2 on the next major push.
- Next build phase: **Phase 3b — connect the vendor shop (profile, categories, offers, hours) to Supabase**, because today a vendor's shop lives only on the phone, so an order cannot be placed end to end without seeding a vendor by SQL. Then Phase 5 (Request now, live tracking, proof photo upload).
- Phase 4 decisions: payment is only recorded (cash, bank transfer or PromptPay, no gateway); a customer may chat before ordering; slots are 30 minutes, default service length 60 minutes. Orders can only be created through the database function place_order, which computes the price on the server.
- Latest work (2026-12-10): session memory system (CLAUDE.md, this file, SessionStart hook, docs:check, pointer files); master plan re-uploaded to the claude.ai Project doc and marked synced.

## Build phases
''', r'''
## Current position
- Build phases 0-6 are built (see table), plus 3b. Version 0.0.2 is released; everything since (Phases 3b, 5, 6) is unreleased and goes out as **0.0.3** on the next major push.
- Next: connect a real Supabase TEST project and run the whole flow on real phones (nothing has run outside the in-process test database), then payments and reviews.
- Run `npm install` after pulling: apps/web and expo-image-picker (customer app) add dependencies.
- Phase 4 decisions: payment is only recorded (cash, bank transfer or PromptPay, no gateway); a customer may chat before ordering; slots are 30 minutes, default service length 60 minutes. Orders can only be created through the database function place_order, which computes the price on the server.
- Latest work (2026-12-10): Phase 3b (shop sync), Phase 5 (Request now, tracking, photos), Phase 6 (website, rewards, affiliates). Patches 07-10 in .patch-backups.

## Build phases
''')
p.replace_once("docs/STATUS.md", r'''| 3 | Vendor app: phone-code sign-in, profile with required photo, catalog, weekly hours, online switch with approval and auto-offline | Done; screens never run on a phone; "send for approval" is local only |
| 4 | Orders, time-slot booking, price lock, chat (4a database and rules, 4b order screens, 4c chat) | Built and tested in an in-process database (59 security tests); screens typecheck but never ran on a phone; nothing run against a live Supabase project |
| 5 | Request now, live tracking, proof of delivery | Not started |
| 6 | Website: Master admin, franchise dashboard, rewards, affiliates | Not started |

## Phase 4 known gaps
- Vendor shop, categories, offers and hours are not synced to Supabase yet (Phase 3b). A test vendor must be seeded by SQL: a franchise (not master), categories, a vendor with approved, published and online all true, a location, a schedule, and offers.
- No proof-photo upload, so "Mark as done" stays blocked in the app (Phase 5). No chat photos (the column exists, no screen or storage bucket).
- No payment gateway or paid status; no expiry for unanswered requests; no cap on active orders.
- A vendor with no weekly hours cannot be booked for a time (an order with no time is still possible).
- Vendors can still set the proof photo count themselves until Phase 5 ties it to real uploads.
- Not stress-tested: two customers booking the same slot at the same moment (a database lock guards it, covered by a sequential test only).

''', r'''| 3 | Vendor app: phone-code sign-in, profile with required photo, catalog, weekly hours, online switch with approval and auto-offline | Done; screens never run on a phone; "send for approval" is local only |
| 4 | Orders, time-slot booking, price lock, chat (4a database and rules, 4b order screens, 4c chat) | Built and tested in an in-process database (59 security tests); screens typecheck but never ran on a phone; nothing run against a live Supabase project |
| 3b | Vendor shop, category, offers and hours sync to Supabase (migration 0005); approval states; shop photo bucket | Built and tested (15 database tests, 12 API tests); screens never ran on a phone |
| 5 | Request now (offers, choose, widening radius), live tracking, proof/before/after photos, chat photos, idle-provider expiry (migration 0006) | Built and tested in the in-process database (22 tests); screens typecheck but never ran on a phone; foreground location only |
| 6 | Website (apps/web, Next.js): sign-in, franchise dashboard with provider approval, Master admin (franchises and staff, categories, rewards, fee plans, affiliates); migration 0007 | Built, builds and typechecks, 14 database tests; never opened against a live Supabase project |

## Known gaps (Phases 4-6)
- To try the apps against Supabase you still need a franchise row (not master) and the Master account created by SQL; categories 101-104 are seeded by migration 0005. Providers then create their shop in the app and franchise staff approve it on the website. The first Master profile must be inserted by SQL (role master); staff are then assigned on the website.
- Location sharing and Request now run only while the app is open (no background tracking, no push "ringing" for new requests: providers see requests by polling every 8 seconds). Background tracking needs expo-task-manager and a development build.
- ETA is a straight line at 25 km/h, not a route. Customers see distance and a rough time, not a map line.
- Idle providers are set offline by app.expire_idle_vendors, which is scheduled by pg_cron only if that extension exists in your project; otherwise schedule it (see migration 0006).
- Coins have no money value yet; order-done coins can be farmed by two accounts trading fake orders (daily caps and once-only rules limit it, no fraud checks yet).
- Affiliate commission is recorded by hand from the website (no payment system yet). Commission length in months and per-plan rates from the plan are not built: one rate per affiliate.
- No affiliate or customer-facing web pages yet; the apps do not yet show an "Enter a code" or "Become an affiliate" screen (the database functions exist: apply_affiliate, use_referral_code).
- The web admin has no vendor detail view (documents, photos, offers) when approving; it lists shop name, category and status only.
- No payment gateway or paid status; no expiry for unanswered requests; no cap on active orders.
- A vendor with no weekly hours cannot be booked for a time (an order with no time is still possible).
- Proof photos are now counted only from real uploads (Phase 5).
- Not stress-tested: two customers booking the same slot at the same moment (a database lock guards it, covered by a sequential test only).

''')
p.replace_once("docs/STATUS.md", r'''
## Known gaps in the setup (checked 2026-12-10)
- No .git directory exists inside ~/Desktop/lelelolo. The GitHub repo cygnusorbit/lelelolo is public but has no branches or commits (empty). Before the first push: git init, add the remote, review `git status`, commit. Update the readme.txt changelog first.
- Start Claude Code sessions in ~/Desktop/lelelolo (the repo root). The SessionStart hook only runs from there or from the three placeholder folders; CLAUDE.md alone loads from subfolders.

''', r'''
## Known gaps in the setup (checked 2026-12-10)
- The repo is a normal git repository pushed to cygnusorbit/lelelolo (tags working-stable-v0.0.1 and -v0.0.2). Pushes are done from the user's own Terminal; update the readme.txt changelog first.
- Start Claude Code sessions in ~/Desktop/lelelolo (the repo root). The SessionStart hook only runs from there or from the three placeholder folders; CLAUDE.md alone loads from subfolders.

''')

p.replace_once("packages/supabase/src/shop.test.ts", r'''  });
  it('lists categories', async () => {
    const { client } = fake([{ data: [{ id: CAT, name: 'Plumbing' }] }]);
    expect(await createShopApi(client).listCategories()).toEqual({ ok: true, data: [{ id: CAT, name: 'Plumbing' }] });
  });
});
''', r'''  });
  it('lists categories', async () => {
    const { client } = fake([{ data: [{ id: CAT, name: 'Plumbing', instant_request: true }, { id: uid(2), name: 'Cleaning', instant_request: false }] }]);
    // The "Request now" flag must survive, otherwise the customer app finds no service to request.
    expect(await createShopApi(client).listCategories()).toEqual({ ok: true, data: [{ id: CAT, name: 'Plumbing', instant: true }, { id: uid(2), name: 'Cleaning', instant: false }] });
  });
});
''')

p.replace_once("packages/supabase/src/shop.ts", r'''  service_location: ServiceLocationSchema, payment_methods: z.array(PaymentMethodSchema), active: z.boolean(),
});
const CategoryRow = z.object({ id: z.string().uuid(), name: z.string() });
const SaveResult = z.object({ offerIds: z.array(z.string().uuid()) });

''', r'''  service_location: ServiceLocationSchema, payment_methods: z.array(PaymentMethodSchema), active: z.boolean(),
});
const CategoryRow = z.object({ id: z.string().uuid(), name: z.string(), instant_request: z.boolean() });
const SaveResult = z.object({ offerIds: z.array(z.string().uuid()) });

''')
p.replace_once("packages/supabase/src/shop.ts", r'''export const createShopApi = (client: SupabaseClient, readFile: ReadFile = readWithFetch) => ({
  async listCategories(): Promise<ApiResult<CategoryInfo[]>> {
    const { data, error } = await client.from('categories').select('id, name').order('name');
    if (error) return failed(error);
    const rows = z.array(CategoryRow).safeParse(data);
    return rows.success ? ok(rows.data) : unexpected();
  },

''', r'''export const createShopApi = (client: SupabaseClient, readFile: ReadFile = readWithFetch) => ({
  async listCategories(): Promise<ApiResult<CategoryInfo[]>> {
    const { data, error } = await client.from('categories').select('id, name, instant_request').order('name');
    if (error) return failed(error);
    const rows = z.array(CategoryRow).safeParse(data);
    return rows.success ? ok(rows.data.map((r) => ({ id: r.id, name: r.name, instant: r.instant_request }))) : unexpected();
  },

''')

p.apply()
