#!/usr/bin/env python3
"""
Patch 2026-12-10_05_phase4-hardening-confirm
Phase 4 bug-hunt fixes: users can no longer move themselves or their shop into another franchise (profiles/vendors/offers policies), offers must match the provider's franchise, web-safe confirm dialog for cancelling orders. Adds 5 security tests.

Run: python3 ~/Desktop/lelelolo/.patch-backups/2026-12-10_05_phase4-hardening-confirm.py   (other location: LELELOLO_ROOT=/path python3 <file>)
Safe: every edit target must be found EXACTLY once, new files are never overwritten, files are backed up first,
nothing is written unless every check passes, and re-running after success does nothing.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("2026-12-10_05_phase4-hardening-confirm")

p.replace_once("apps/customer/app/orders/[id].tsx", r'''import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Alert, Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { customerCanCancel } from '@lelelolo/types';
import { Button, OrderDetailView, Screen } from '@lelelolo/ui';
import { useApis, useOrderDetail } from '../../src/state/session';

''', r'''import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { customerCanCancel } from '@lelelolo/types';
import { Button, OrderDetailView, Screen, confirmAction } from '@lelelolo/ui';
import { useApis, useOrderDetail } from '../../src/state/session';

''')
p.replace_once("apps/customer/app/orders/[id].tsx", r'''    await reload();
  };
  const cancel = () => {
    Alert.alert('Cancel this order?', 'This cannot be undone.', [
      { text: 'Keep order', style: 'cancel' },
      { text: 'Cancel order', style: 'destructive', onPress: async () => {
        if (!apis) return;
        const r = await apis.orders.setStatus(order.id, 'cancelled');
        setProblem(r.ok ? null : r.message);
        await reload();
      } },
    ]);
  };

''', r'''    await reload();
  };
  const cancel = async () => {
    if (!apis || !(await confirmAction('Cancel this order?', 'This cannot be undone.', 'Cancel order'))) return;
    const r = await apis.orders.setStatus(order.id, 'cancelled');
    setProblem(r.ok ? null : r.message);
    await reload();
  };

''')
p.replace_once("apps/customer/app/orders/[id].tsx", r'''      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? error}</Text> : null}
      {conversationId ? <Button label="Chat with the provider" variant="secondary" onPress={() => router.push({ pathname: '/chat/[id]', params: { id: conversationId } })} /> : null}
      {customerCanCancel(order.status) ? <Button label="Cancel order" variant="secondary" onPress={cancel} /> : null}
    </Screen>
  );
''', r'''      {problem ?? error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? error}</Text> : null}
      {conversationId ? <Button label="Chat with the provider" variant="secondary" onPress={() => router.push({ pathname: '/chat/[id]', params: { id: conversationId } })} /> : null}
      {customerCanCancel(order.status) ? <Button label="Cancel order" variant="secondary" onPress={() => { void cancel(); }} /> : null}
    </Screen>
  );
''')

p.replace_once("apps/vendor/app/orders/[id].tsx", r'''import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Alert, Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { canProposeExtra, vendorActions, type OrderAction } from '@lelelolo/types';
import { Button, Card, OrderDetailView, Screen, TextField } from '@lelelolo/ui';
import { bahtToMinor } from '@lelelolo/vendor-core';
import { useApis, useOrderDetail } from '../../src/state/AuthProvider';
''', r'''import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { canProposeExtra, vendorActions, type OrderAction } from '@lelelolo/types';
import { Button, Card, OrderDetailView, Screen, TextField, confirmAction } from '@lelelolo/ui';
import { bahtToMinor } from '@lelelolo/vendor-core';
import { useApis, useOrderDetail } from '../../src/state/AuthProvider';
''')
p.replace_once("apps/vendor/app/orders/[id].tsx", r'''    await reload();
  };
  const press = (a: OrderAction) => {
    if (a.to !== 'cancelled') { void run(a.to); return; }
    Alert.alert(`${a.label}?`, 'This cannot be undone.', [
      { text: 'Go back', style: 'cancel' },
      { text: a.label, style: 'destructive', onPress: () => { void run('cancelled'); } },
    ]);
  };
  const propose = async () => {
''', r'''    await reload();
  };
  const press = async (a: OrderAction) => {
    if (a.to === 'cancelled' && !(await confirmAction(`${a.label}?`, 'This cannot be undone.', a.label))) return;
    await run(a.to);
  };
  const propose = async () => {
''')
p.replace_once("apps/vendor/app/orders/[id].tsx", r'''          {actions.map((a) => (
            <View key={a.to} style={{ gap: spacing.xs }}>
              <Button label={a.label} variant={a.to === 'cancelled' ? 'secondary' : 'primary'} disabled={a.blockedReason !== undefined} onPress={() => press(a)} />
              {a.blockedReason ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{a.blockedReason} (photo upload arrives in the next phase)</Text> : null}
            </View>
''', r'''          {actions.map((a) => (
            <View key={a.to} style={{ gap: spacing.xs }}>
              <Button label={a.label} variant={a.to === 'cancelled' ? 'secondary' : 'primary'} disabled={a.blockedReason !== undefined} onPress={() => { void press(a); }} />
              {a.blockedReason ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{a.blockedReason} (photo upload arrives in the next phase)</Text> : null}
            </View>
''')

p.replace_once("packages/db-tests/src/signup.test.ts", r'''import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, makeDb } from './harness';

let db: PGlite;
''', r'''import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
''')
p.replace_once("packages/db-tests/src/signup.test.ts", r'''  });
});
''', r'''  });
});

describe('tenant isolation cannot be changed by the user', () => {
  it('a customer cannot move themselves into another franchise', async () => {
    await errorOf(db, ID.custA, `update profiles set franchise_id = '${ID.fB}' where id = '${ID.custA}'`);
    const r = await as<{ franchise_id: string }>(db, ID.master, `select franchise_id from profiles where id = '${ID.custA}'`);
    expect(r[0]?.franchise_id).toBe(ID.fA);
  });
  it('a customer can still edit their own name', async () => {
    expect(await as(db, ID.custA, `update profiles set display_name = 'New name' where id = '${ID.custA}' returning id`)).toHaveLength(1);
  });
  it('a provider cannot move their shop into another franchise or forge an offer for it', async () => {
    expect(await errorOf(db, ID.vendorA, `update vendors set franchise_id = '${ID.fB}' where id = '${ID.vendorA}'`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `insert into offers (franchise_id, vendor_id, category_id, title, price_minor) values ('${ID.fB}','${ID.vendorA}','${ID.cat}','Forged',1)`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `insert into offers (franchise_id, vendor_id, category_id, title, price_minor) values ('${ID.fA}','${ID.vendorA}','${ID.cat}','Genuine',1)`)).toBeNull();
  });
  it('a provider can still edit their own shop details', async () => {
    expect(await as(db, ID.vendorA, `update vendors set shop_name = 'Renamed' where id = '${ID.vendorA}' returning id`)).toHaveLength(1);
  });
});

describe('extra charge insert without a franchise id (as the app sends it)', () => {
  it('fills the franchise from the order', async () => {
    const o = await as<{ id: string }>(db, ID.custA, `select public.place_order('${ID.vendorA}', '[{"offer_id":"${ID.offerA}","quantity":1}]'::jsonb, null, 'cash') as id`);
    await as(db, ID.vendorA, `update orders set status = 'accepted' where id = '${o[0]?.id}'`);
    const x = await as<{ franchise_id: string; status: string }>(db, ID.vendorA, `insert into order_extras (order_id, description, amount_minor) values ('${o[0]?.id}','Pipe',500) returning franchise_id, status`);
    expect(x[0]).toEqual({ franchise_id: ID.fA, status: 'proposed' });
  });
});
''')

p.create("packages/ui/src/confirm.ts", r'''import { Alert, Platform } from 'react-native';

/** Asks "are you sure?" for something that cannot be undone. Works on phones (Alert) and on the web (window.confirm, because Alert does nothing there). */
export const confirmAction = (title: string, message: string, confirmLabel: string): Promise<boolean> =>
  new Promise((resolve) => {
    if (Platform.OS === 'web') {
      const ask = (globalThis as { confirm?: (text: string) => boolean }).confirm;
      resolve(ask ? ask(`${title}\n${message}`) : false);
      return;
    }
    Alert.alert(
      title,
      message,
      [
        { text: 'Go back', style: 'cancel', onPress: () => resolve(false) },
        { text: confirmLabel, style: 'destructive', onPress: () => resolve(true) },
      ],
      { cancelable: true, onDismiss: () => resolve(false) },
    );
  });
''')

p.replace_once("packages/ui/src/index.ts", r'''export * from './ChatThread';
export * from './OrderViews';
''', r'''export * from './ChatThread';
export * from './OrderViews';
export * from './confirm';
''')

p.replace_once("supabase/migrations/0004_signup_profiles.sql", r'''
create trigger on_auth_user_created after insert on auth.users for each row execute function app.handle_new_user();
''', r'''
create trigger on_auth_user_created after insert on auth.users for each row execute function app.handle_new_user();

-- ===== Tenant isolation hardening =====
-- A person must not be able to move themselves (or their shop) into another franchise.
drop policy profiles_self_update on profiles;
create policy profiles_self_update on profiles for update to authenticated
  using (id = auth.uid())
  with check (
    id = auth.uid()
    and role = (select role from profiles where id = auth.uid())
    and franchise_id is not distinct from (select franchise_id from profiles where id = auth.uid())
  );

drop policy vendors_update_own on vendors;
create policy vendors_update_own on vendors for update to authenticated
  using (id = auth.uid())
  with check (
    id = auth.uid()
    and approved = (select approved from vendors where id = auth.uid())
    and franchise_id = (select franchise_id from vendors where id = auth.uid())
  );

-- An offer always belongs to the same franchise as its provider.
drop policy offers_write_own on offers;
create policy offers_write_own on offers for all to authenticated
  using (vendor_id = auth.uid() or app.is_master())
  with check (
    app.is_master()
    or (vendor_id = auth.uid() and franchise_id = (select franchise_id from vendors where id = auth.uid()))
  );
''')

p.apply()
