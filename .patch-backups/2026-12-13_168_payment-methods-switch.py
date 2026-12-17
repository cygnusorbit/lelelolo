"""Phase 32: the Master switches each payment method on or off (cash only at first launch).
Database: table payment_method_settings, functions enabled_payment_methods / set_payment_method_enabled, and a trigger on orders and service_requests
so a switched-off method is refused whatever app sends it. Website: Payment methods card on Pro and plans. Customer app: order and Request now show only
the methods that are on. Vendor app: the Catalog lists only those methods. Docs: plan lines 150 and 304, STATUS, changelog."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("168_payment-methods-switch")

# ---------------------------------------------------------------- database
p.create("supabase/migrations/0045_payment_methods_switch.sql", r"""-- 0045: the Master switches each payment method on or off (Phase 32). First launch: cash only.
-- The switch is enforced here, in the database, so an old app or a hand-made call cannot use a method that is off.
-- Orders that already exist keep the method they were made with; only NEW orders and requests are checked.

create table payment_method_settings (
  method app.payment_method primary key,
  enabled boolean not null default false,
  updated_at timestamptz not null default now()
);
insert into payment_method_settings (method, enabled) values ('cash', true), ('bank_transfer', false), ('promptpay', false);
alter table payment_method_settings enable row level security;
revoke all on payment_method_settings from anon, authenticated;

-- Anyone may ask which methods are on (browsing customers and vendors need it); nothing else is exposed.
create function public.enabled_payment_methods() returns app.payment_method[]
language sql stable security definer set search_path = public as $$
  select coalesce(array_agg(method order by method), '{}'::app.payment_method[]) from payment_method_settings where enabled
$$;
revoke all on function public.enabled_payment_methods() from public;
grant execute on function public.enabled_payment_methods() to anon, authenticated;

create function public.set_payment_method_enabled(p_method app.payment_method, p_on boolean) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the Master can change payment methods'; end if;
  if p_on is null then raise exception 'say whether the payment method is on or off'; end if;
  perform 1 from payment_method_settings for update;
  if not p_on and not exists (select 1 from payment_method_settings where enabled and method <> p_method) then
    raise exception 'at least one payment method must stay on';
  end if;
  update payment_method_settings set enabled = p_on, updated_at = now() where method = p_method;
end $$;
revoke all on function public.set_payment_method_enabled(app.payment_method, boolean) from public, anon;
grant execute on function public.set_payment_method_enabled(app.payment_method, boolean) to authenticated;

create function app.require_enabled_payment_method() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if not exists (select 1 from payment_method_settings where method = new.payment_method and enabled) then
    raise exception 'this payment method is not available right now';
  end if;
  return new;
end $$;
create trigger orders_payment_method_on before insert on orders for each row execute function app.require_enabled_payment_method();
create trigger requests_payment_method_on before insert on service_requests for each row execute function app.require_enabled_payment_method();
""")
p.replace_once("packages/db-tests/src/harness.ts",
    "  await db.exec(migration('0044_category_groups.sql'));\n",
    "  await db.exec(migration('0044_category_groups.sql'));\n  await db.exec(migration('0045_payment_methods_switch.sql'));\n",
    done_if="0045_payment_methods_switch")
p.create("packages/db-tests/src/paymentMethods.test.ts", r"""import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

const CAT_PLUMB = '00000000-0000-4000-8000-000000000101'; // instant request
let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const enabled = async (who: string | 'anon' = ID.custA) => (await as<{ m: string[] }>(db, who, 'select public.enabled_payment_methods()::text[] as m'))[0]!.m;
const request = (payment: string) => `select public.create_request('${CAT_PLUMB}', 'Leaking tap', 50000, '${payment}', 13.7563, 100.5018)`;

describe('payment methods switch', () => {
  it('starts with cash only, and anyone may read which methods are on', async () => {
    expect(await enabled()).toEqual(['cash']);
    expect(await enabled('anon')).toEqual(['cash']);
    expect(await errorOf(db, ID.custA, 'select * from payment_method_settings')).toMatch(/permission denied/);
  });

  it('only the Master changes it, and at least one method stays on', async () => {
    expect(await errorOf(db, ID.custA, `select public.set_payment_method_enabled('promptpay', true)`)).toContain('only the Master');
    expect(await errorOf(db, ID.staffA, `select public.set_payment_method_enabled('promptpay', true)`)).toContain('only the Master');
    expect(await errorOf(db, 'anon', `select public.set_payment_method_enabled('promptpay', true)`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `select public.set_payment_method_enabled('cash', false)`)).toContain('at least one');
    expect(await errorOf(db, ID.master, `select public.set_payment_method_enabled('promptpay', null)`)).toContain('on or off');
    expect(await errorOf(db, ID.master, `select public.set_payment_method_enabled('promptpay', true)`)).toBeNull();
    expect(await enabled()).toEqual(['cash', 'promptpay']);
    expect(await errorOf(db, ID.master, `select public.set_payment_method_enabled('cash', false)`)).toBeNull();
    expect(await enabled()).toEqual(['promptpay']);
  });

  it('refuses a new request with a method that is off, and accepts it once the Master switches it on', async () => {
    await db.exec(`update vendors set category_id = '${CAT_PLUMB}'`);
    expect(await errorOf(db, ID.custA, request('promptpay'))).toContain('not available');
    expect(await errorOf(db, ID.custA, request('bank_transfer'))).toContain('not available');
    expect(await errorOf(db, ID.custA, request('cash'))).toBeNull();
    await as(db, ID.master, `select public.set_payment_method_enabled('promptpay', true)`);
    expect(await errorOf(db, ID.custA2, request('promptpay'))).toBeNull();
  });

  it('refuses a new order with a method that is off', async () => {
    const insert = (payment: string) => `insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, payment_method)
      values ('${ID.fA}', '${ID.custA}', '${ID.vendorA}', 100, '${payment}')`;
    await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`);
    await expect(db.exec(insert('bank_transfer'))).rejects.toThrow(/not available/);
    await expect(db.exec(insert('cash'))).resolves.not.toThrow();
  });

  it('leaves an order that already exists alone when its method is switched off later', async () => {
    await as(db, ID.master, `select public.set_payment_method_enabled('promptpay', true)`);
    await db.exec(`update orders set payment_method = 'promptpay' where id = '${ID.orderA}'`);
    await as(db, ID.master, `select public.set_payment_method_enabled('promptpay', false)`);
    expect((await db.query<{ p: string }>(`select payment_method p from orders where id = '${ID.orderA}'`)).rows[0]!.p).toBe('promptpay');
  });
});
""")

# ---------------------------------------------------------------- shared API
p.replace_once("packages/supabase/src/platform.ts",
    "  NotificationPrefsRowSchema, NotificationRowSchema, defaultNotificationPrefs, feedbackProblem, toNotificationView,\n",
    "  NotificationPrefsRowSchema, NotificationRowSchema, PaymentMethodSchema, defaultNotificationPrefs, feedbackProblem, toNotificationView,\n"
    "  type PaymentMethodValue,\n",
    done_if="PaymentMethodSchema, defaultNotificationPrefs")
p.replace_once("packages/supabase/src/platform.ts",
    "  const api = {\n    async listNotifications(",
    "  const api = {\n"
    "    /** The payment methods the Master has switched on (cash only at first launch). Open to everyone, signed in or not. */\n"
    "    async enabledPaymentMethods(): Promise<ApiResult<PaymentMethodValue[]>> {\n"
    "      const { data, error } = await client.rpc('enabled_payment_methods');\n"
    "      if (error) return failed(error);\n"
    "      const parsed = z.array(PaymentMethodSchema).safeParse(data);\n"
    "      return parsed.success ? ok(parsed.data) : unexpected();\n"
    "    },\n"
    "    async listNotifications(",
    done_if="async enabledPaymentMethods")

# ---------------------------------------------------------------- website
p.create("apps/web/src/components/PaymentMethodsCard.tsx", r"""'use client';
import { PaymentMethodSchema, paymentLabel, paymentMethods, type PaymentMethodValue } from '@lelelolo/types';
import { z } from 'zod';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Card, Muted, Notice, Row, Switch } from './ui';

/**
 * The Master switches each payment method on or off. Customers and vendors see only the methods that are on, and the database refuses the others.
 * At first launch only cash is on. Orders already made keep their method.
 */
export const PaymentMethodsCard = () => {
  const client = getClient();
  const enabled = useLoad(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const { data, error } = await client.rpc('enabled_payment_methods');
    if (error) return { data: null, error };
    const parsed = z.array(PaymentMethodSchema).safeParse(data);
    return parsed.success ? { data: parsed.data, error: null } : { data: null, error: { message: 'The payment methods could not be read.' } };
  });
  const { busy, message, run } = useAction();

  const set = async (method: PaymentMethodValue, on: boolean) => {
    if (!client) return;
    await run(async () => client.rpc('set_payment_method_enabled', { p_method: method, p_on: on }), 'Saved', enabled.reload);
  };

  const on = enabled.data ?? [];
  return (
    <Card title="Payment methods">
      <Muted>Switch each way of paying on or off. Customers and vendors see only the methods that are on, and the database refuses the others, even from an old app. At least one must stay on. Orders already made keep the method they were made with.</Muted>
      {enabled.error ? <Notice kind="error">{enabled.error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      {paymentMethods.map((m) => (
        <Row key={m}><Switch label={`${paymentLabel[m]} (${m})`} value={on.includes(m)} disabled={busy || enabled.loading} onChange={(next) => { void set(m, next); }} /></Row>
      ))}
    </Card>
  );
};
""")
p.replace_once("apps/web/src/app/admin/plans/page.tsx",
    "import { BillingSettingsCard } from '../../../components/BillingSettingsCard';\n",
    "import { BillingSettingsCard } from '../../../components/BillingSettingsCard';\nimport { PaymentMethodsCard } from '../../../components/PaymentMethodsCard';\n",
    done_if="PaymentMethodsCard }")
p.replace_once("apps/web/src/app/admin/plans/page.tsx",
    "      <BillingSettingsCard />\n",
    "      <PaymentMethodsCard />\n      <BillingSettingsCard />\n",
    done_if="<PaymentMethodsCard />")

# ---------------------------------------------------------------- customer app
p.create("apps/customer/src/state/useEnabledPaymentMethods.ts", r"""import { useEffect, useState } from 'react';
import type { PaymentMethodValue } from '@lelelolo/types';
import { useApis } from './session';

/**
 * The payment methods the Master has switched on. Cash until the answer arrives: cash is the only method on at first launch,
 * and the database refuses any method that is off, so a wrong guess here can never place an order.
 */
export const useEnabledPaymentMethods = (): readonly PaymentMethodValue[] => {
  const apis = useApis();
  const [methods, setMethods] = useState<readonly PaymentMethodValue[]>(['cash']);
  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.platform.enabledPaymentMethods().then((r) => { if (alive && r.ok && r.data.length > 0) setMethods(r.data); });
    return () => { alive = false; };
  }, [apis]);
  return methods;
};
""")
ORDER = "apps/customer/app/order/[vendorId].tsx"
p.replace_once(ORDER, "formatLocalTime, paymentLabel, paymentMethods, upcomingDays,", "formatLocalTime, paymentLabel, upcomingDays,", done_if="formatLocalTime, paymentLabel, upcomingDays,")
p.replace_once(ORDER, "import { usePreferredPayment } from '../../src/state/usePreferredPayment';\n",
    "import { usePreferredPayment } from '../../src/state/usePreferredPayment';\nimport { useEnabledPaymentMethods } from '../../src/state/useEnabledPaymentMethods';\n", done_if="useEnabledPaymentMethods")
p.replace_once(ORDER, "  const [payment, setPayment] = usePreferredPayment();\n",
    "  const [payment, setPayment] = usePreferredPayment();\n  const enabledPayments = useEnabledPaymentMethods();\n"
    "  const paymentChoice = enabledPayments.includes(payment) ? payment : enabledPayments[0] ?? payment;\n", done_if="const paymentChoice")
p.replace_once(ORDER, "      paymentMethod: payment,\n", "      paymentMethod: paymentChoice,\n", done_if="paymentMethod: paymentChoice,")
p.replace_once(ORDER, "{paymentMethods.map((m) => <Chip key={m} label={paymentLabel[m]} selected={m === payment} onPress={() => setPayment(m)} />)}",
    "{enabledPayments.map((m) => <Chip key={m} label={paymentLabel[m]} selected={m === paymentChoice} onPress={() => setPayment(m)} />)}", done_if="enabledPayments.map")
REQ = "apps/customer/app/request/new.tsx"
p.replace_once(REQ, "import { bahtToMinor, paymentLabel, paymentMethods, REQUEST_EXPIRY_MINUTES,", "import { bahtToMinor, paymentLabel, REQUEST_EXPIRY_MINUTES,", done_if="import { bahtToMinor, paymentLabel, REQUEST_EXPIRY_MINUTES,")
p.replace_once(REQ, "import { usePreferredPayment } from '../../src/state/usePreferredPayment';\n",
    "import { usePreferredPayment } from '../../src/state/usePreferredPayment';\nimport { useEnabledPaymentMethods } from '../../src/state/useEnabledPaymentMethods';\n", done_if="useEnabledPaymentMethods")
p.replace_once(REQ, "  const [payment, setPayment] = usePreferredPayment();\n",
    "  const [payment, setPayment] = usePreferredPayment();\n  const enabledPayments = useEnabledPaymentMethods();\n"
    "  const paymentChoice = enabledPayments.includes(payment) ? payment : enabledPayments[0] ?? payment;\n", done_if="const paymentChoice")
p.replace_once(REQ, "paymentMethod: payment, location: here", "paymentMethod: paymentChoice, location: here", done_if="paymentMethod: paymentChoice")
p.replace_once(REQ, "{paymentMethods.map((m) => <Chip key={m} label={paymentLabel[m]} selected={m === payment} onPress={() => setPayment(m)} />)}",
    "{enabledPayments.map((m) => <Chip key={m} label={paymentLabel[m]} selected={m === paymentChoice} onPress={() => setPayment(m)} />)}", done_if="enabledPayments.map")

# ---------------------------------------------------------------- vendor app
p.create("apps/vendor/src/state/useEnabledPaymentMethods.ts", r"""import { useEffect, useState } from 'react';
import type { PaymentMethodValue } from '@lelelolo/types';
import { useApis } from './AuthProvider';

/**
 * The payment methods the Master has switched on. Cash until the answer arrives (cash is the only method on at first launch);
 * the database refuses any method that is off, so a wrong guess here can never place an order.
 */
export const useEnabledPaymentMethods = (): readonly PaymentMethodValue[] => {
  const apis = useApis();
  const [methods, setMethods] = useState<readonly PaymentMethodValue[]>(['cash']);
  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.platform.enabledPaymentMethods().then((r) => { if (alive && r.ok && r.data.length > 0) setMethods(r.data); });
    return () => { alive = false; };
  }, [apis]);
  return methods;
};
""")
CAT = "apps/vendor/app/catalog.tsx"
p.replace_once(CAT, "import { useVendor } from '../src/state/VendorProvider';\n",
    "import { useVendor } from '../src/state/VendorProvider';\nimport { useEnabledPaymentMethods } from '../src/state/useEnabledPaymentMethods';\n", done_if="useEnabledPaymentMethods")
p.replace_once(CAT, "  const { state, dispatch } = useVendor();\n", "  const { state, dispatch } = useVendor();\n  const enabledPayments = useEnabledPaymentMethods();\n", done_if="const enabledPayments")
p.replace_once(CAT, "paymentMethods: payments });", "paymentMethods: payments.filter((m) => enabledPayments.includes(m)) });", done_if="payments.filter((m) => enabledPayments")
p.replace_once(CAT, "      {paymentMethods.map((m) => (\n", "      {paymentMethods.filter((m) => enabledPayments.includes(m)).map((m) => (\n", done_if="paymentMethods.filter((m) => enabledPayments")

# ---------------------------------------------------------------- docs (rule 17)
p.replace_once("docs/MASTER_PLAN.md",
    "- Payment methods: cash, bank transfer or a PromptPay QR code, shown on offers.\n",
    "- Payment methods: cash, bank transfer or a PromptPay QR code, shown on offers. **First launch is cash only:** the Master switches each method on or off on the website (Pro and plans, Payment methods card), customers and vendors see only the methods that are on, and the database refuses a method that is off.\n",
    done_if="First launch is cash only")
p.replace_once("docs/MASTER_PLAN.md",
    "- Vendors set their own payment methods. Payment is manual at launch, and in-app payment is the next big release.\n",
    "- Vendors set their own payment methods, from the ones the Master has switched on (cash only at first launch). Payment is manual at launch, and in-app payment is the next big release.\n",
    done_if="from the ones the Master has switched on")
p.replace_once("docs/STATUS.md", "- Phase 31 (2026-12-13): names and missing pages.",
    "- Phase 32 (2026-12-13): the Master switches each payment method on or off (website: Pro and plans, Payment methods card; migration 0045, not yet applied to TEST). "
    "Cash only is the first-launch setting. The database refuses a new order or Request now with a method that is off (trigger on orders and service_requests); the customer app (order, Request now) and the vendor app (Catalog) show only the methods that are on. "
    "Orders already made keep their method. Edge case: a request made while a method was on cannot be accepted into an order after that method is switched off. "
    "Docs changed: MASTER_PLAN lines 150 and 304 (re-upload to the claude.ai Project doc, then `python3 scripts/check-docs.py --mark-synced`). Unreleased.\n"
    "- Phase 31 (2026-12-13): names and missing pages.", done_if="- Phase 32 (2026-12-13)")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n",
    "  == Unreleased (goes into the next major push) ==\n"
    "  2026-12-13  Phase 32 (migration 0045): the Master switches each payment method on or off from Pro and plans (Payment methods card). Cash only is the first-launch setting. A method that is off is refused by the database for new orders and Request now, and hidden in the customer app (order, Request now) and the vendor app (Catalog). Orders already made keep their method.\n",
    done_if="Phase 32 (migration 0045)")
p.apply()
