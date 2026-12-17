"""Release 1.5 coin vouchers + Grab parity E8 (Rewards: Catalogue and Ways to earn).
Followed: MASTER_PLAN line 243 (Release 1.5, vendor vouchers priced in coins that the vendor scans in store), Names table. Names Catalogue, Ways to earn, Vouchers added 2026-12-16 under the user's instruction 'Do E2 - E8, no questions'."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("198_vouchers-e8")

p.create("packages/types/src/vouchers.ts", r"""import { z } from 'zod';

/** Coin vouchers (migration 0054) and Ways to earn (0055). */
export const VoucherRowSchema = z.object({
  id: z.string().uuid(), vendor_id: z.string().uuid(), title: z.string(), coin_price: z.number().int(), stock: z.number().int().nullable(),
  per_customer_limit: z.number().int(), valid_days: z.number().int(), ends_at: z.string().nullable(), active: z.boolean(),
  vendors: z.object({ shop_name: z.string() }).nullable().optional(),
});
export type VoucherView = { id: string; vendorId: string; shopName: string; title: string; coinPrice: number; stock: number | null; perCustomerLimit: number; validDays: number; endsAtMs: number | null; active: boolean };
export const toVoucherView = (r: z.infer<typeof VoucherRowSchema>): VoucherView => ({
  id: r.id, vendorId: r.vendor_id, shopName: r.vendors?.shop_name ?? '', title: r.title, coinPrice: r.coin_price, stock: r.stock,
  perCustomerLimit: r.per_customer_limit, validDays: r.valid_days, endsAtMs: r.ends_at === null ? null : Date.parse(r.ends_at), active: r.active,
});

export const ClaimRowSchema = z.object({
  id: z.string().uuid(), code: z.string(), status: z.enum(['active', 'redeemed']), coin_price: z.number().int(), expires_at: z.string(), redeemed_at: z.string().nullable(),
  vouchers: z.object({ title: z.string(), vendors: z.object({ shop_name: z.string() }).nullable().optional() }).nullable(),
});
export type ClaimView = { id: string; code: string; status: 'active' | 'redeemed' | 'expired'; coinPrice: number; expiresAtMs: number; title: string; shopName: string };
/** A claim past its end date that was never used shows as expired. */
export const toClaimView = (r: z.infer<typeof ClaimRowSchema>, nowMs: number): ClaimView => {
  const expiresAtMs = Date.parse(r.expires_at);
  return { id: r.id, code: r.code, status: r.status === 'active' && expiresAtMs <= nowMs ? 'expired' : r.status, coinPrice: r.coin_price, expiresAtMs, title: r.vouchers?.title ?? '', shopName: r.vouchers?.vendors?.shop_name ?? '' };
};

export const WayRowSchema = z.object({ action: z.string(), coins: z.number().int(), xp: z.number().int(), once_per_user: z.boolean(), daily_cap: z.number().int().nullable(), hold_days: z.number().int() });
export type WayToEarn = { action: string; coins: number; xp: number; oncePerUser: boolean; dailyCap: number | null; holdDays: number };
export const toWayToEarn = (r: z.infer<typeof WayRowSchema>): WayToEarn => ({ action: r.action, coins: r.coins, xp: r.xp, oncePerUser: r.once_per_user, dailyCap: r.daily_cap, holdDays: r.hold_days });
/** A readable name for an action code nobody has a translation for: "order_done" becomes "Order done". */
export const humaniseAction = (action: string): string => {
  const words = action.replace(/[_-]+/g, ' ').trim();
  return words === '' ? action : words.charAt(0).toUpperCase() + words.slice(1);
};

export type VoucherDraft = { id: string | null; title: string; coinPrice: string; stock: string; validDays: string; active: boolean };
export const emptyVoucherDraft: VoucherDraft = { id: null, title: '', coinPrice: '', stock: '', validDays: '30', active: true };
/** Whole numbers only. Returns null when the text is not one. */
export const wholeNumber = (text: string): number | null => (/^\d{1,6}$/.test(text.trim()) ? Number(text.trim()) : null);
/** What is wrong with a voucher form, as a translation key, or null when it is fine. */
export const voucherProblem = (d: VoucherDraft): 'voucher.err.title' | 'voucher.err.price' | 'voucher.err.stock' | 'voucher.err.days' | null => {
  if (d.title.trim() === '' || d.title.trim().length > 80) return 'voucher.err.title';
  const price = wholeNumber(d.coinPrice);
  if (price === null || price < 1 || price > 100000) return 'voucher.err.price';
  if (d.stock.trim() !== '' && wholeNumber(d.stock) === null) return 'voucher.err.stock';
  const days = wholeNumber(d.validDays);
  if (days === null || days < 1 || days > 365) return 'voucher.err.days';
  return null;
};
""")
p.create("packages/types/src/vouchers.test.ts", r"""import { describe, expect, it } from 'vitest';
import { emptyVoucherDraft, humaniseAction, toClaimView, voucherProblem, wholeNumber } from './vouchers';

const claim = (status: 'active' | 'redeemed', expires: string) => ({ id: '00000000-0000-0000-0000-000000000001', code: 'ABCDEF0123', status, coin_price: 10, expires_at: expires, redeemed_at: status === 'redeemed' ? expires : null, vouchers: { title: 'Free check' } });

describe('vouchers', () => {
  it('whole numbers only', () => {
    expect(wholeNumber(' 40 ')).toBe(40);
    expect(wholeNumber('4.5')).toBeNull();
    expect(wholeNumber('-3')).toBeNull();
    expect(wholeNumber('')).toBeNull();
  });
  it('a voucher form is checked field by field', () => {
    const ok = { ...emptyVoucherDraft, title: 'Free check', coinPrice: '40' };
    expect(voucherProblem(ok)).toBeNull();
    expect(voucherProblem({ ...ok, title: ' ' })).toBe('voucher.err.title');
    expect(voucherProblem({ ...ok, coinPrice: '0' })).toBe('voucher.err.price');
    expect(voucherProblem({ ...ok, stock: 'x' })).toBe('voucher.err.stock');
    expect(voucherProblem({ ...ok, stock: '' })).toBeNull();
    expect(voucherProblem({ ...ok, validDays: '400' })).toBe('voucher.err.days');
  });
  it('an unused claim past its end shows as expired; a used one stays used', () => {
    const now = Date.parse('2026-12-16T00:00:00Z');
    expect(toClaimView(claim('active', '2026-12-15T00:00:00Z'), now).status).toBe('expired');
    expect(toClaimView(claim('active', '2026-12-20T00:00:00Z'), now).status).toBe('active');
    expect(toClaimView(claim('redeemed', '2026-12-15T00:00:00Z'), now).status).toBe('redeemed');
  });
  it('an action code without a translation reads as words', () => {
    expect(humaniseAction('order_done')).toBe('Order done');
  });
});
""")
p.replace_once("packages/types/src/index.ts", "export * from './onboarding';", "export * from './onboarding';\nexport * from './vouchers';", done_if="./vouchers")

p.create("packages/supabase/src/vouchers.ts", r"""import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  ClaimRowSchema, VoucherRowSchema, WayRowSchema, toClaimView, toVoucherView, toWayToEarn, voucherProblem, wholeNumber,
  type ClaimView, type VoucherDraft, type VoucherView, type WayToEarn,
} from '@lelelolo/types';
import { translate } from '@lelelolo/i18n';
import { failed, ok, unexpected, type ApiResult } from './result';

const VOUCHER_COLUMNS = 'id, vendor_id, title, coin_price, stock, per_customer_limit, valid_days, ends_at, active, vendors(shop_name)';

/** Coin vouchers: a Vendor makes them, a Customer claims them with coins, the Vendor redeems the code in store (migration 0054). Ways to earn (0055). */
export const createVouchersApi = (client: SupabaseClient, getUserId: () => string | null) => ({
  /** Live vouchers for the Catalogue. */
  async catalogue(): Promise<ApiResult<VoucherView[]>> {
    const { data, error } = await client.from('vouchers').select(VOUCHER_COLUMNS).eq('active', true).order('created_at', { ascending: false }).limit(100);
    if (error) return failed(error);
    const parsed = z.array(VoucherRowSchema).safeParse(data);
    if (!parsed.success) return unexpected();
    const now = Date.now();
    return ok(parsed.data.map(toVoucherView).filter((v) => v.endsAtMs === null || v.endsAtMs > now));
  },
  /** The signed-in Vendor's own vouchers, switched-off ones included. */
  async mine(): Promise<ApiResult<VoucherView[]>> {
    const userId = getUserId();
    if (!userId) return unexpected();
    const { data, error } = await client.from('vouchers').select(VOUCHER_COLUMNS).eq('vendor_id', userId).order('created_at', { ascending: false });
    if (error) return failed(error);
    const parsed = z.array(VoucherRowSchema).safeParse(data);
    return parsed.success ? ok(parsed.data.map(toVoucherView)) : unexpected();
  },
  async save(d: VoucherDraft): Promise<ApiResult<string>> {
    const problem = voucherProblem(d);
    if (problem) return { ok: false, message: translate(problem) };
    const { data, error } = await client.rpc('save_voucher', {
      p_id: d.id, p_title: d.title.trim(), p_price: wholeNumber(d.coinPrice), p_stock: d.stock.trim() === '' ? null : wholeNumber(d.stock),
      p_limit: 1, p_valid_days: wholeNumber(d.validDays), p_ends_at: null, p_active: d.active,
    });
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  },
  async claim(voucherId: string): Promise<ApiResult<{ code: string }>> {
    const { data, error } = await client.rpc('claim_voucher', { p_voucher: voucherId });
    if (error) return failed(error);
    const parsed = z.object({ code: z.string() }).safeParse(data);
    return parsed.success ? ok({ code: parsed.data.code }) : unexpected();
  },
  /** The Customer's claimed vouchers, newest first. */
  async myClaims(): Promise<ApiResult<ClaimView[]>> {
    const { data, error } = await client.from('voucher_claims').select('id, code, status, coin_price, expires_at, redeemed_at, vouchers(title, vendors(shop_name))').order('claimed_at', { ascending: false }).limit(100);
    if (error) return failed(error);
    const parsed = z.array(ClaimRowSchema).safeParse(data);
    if (!parsed.success) return unexpected();
    const now = Date.now();
    return ok(parsed.data.map((r) => toClaimView(r, now)));
  },
  /** The Vendor enters the code in store. */
  async redeem(code: string): Promise<ApiResult<{ title: string }>> {
    const { data, error } = await client.rpc('redeem_voucher', { p_code: code });
    if (error) return failed(error);
    const parsed = z.object({ title: z.string() }).safeParse(data);
    return parsed.success ? ok({ title: parsed.data.title }) : unexpected();
  },
  async waysToEarn(): Promise<ApiResult<WayToEarn[]>> {
    const { data, error } = await client.rpc('ways_to_earn');
    if (error) return failed(error);
    const parsed = z.array(WayRowSchema).safeParse(data);
    return parsed.success ? ok(parsed.data.map(toWayToEarn)) : unexpected();
  },
});
export type VouchersApi = ReturnType<typeof createVouchersApi>;
""")
p.replace_once("packages/supabase/src/index.ts", "export * from './rewards';", "export * from './rewards';\nexport * from './vouchers';", done_if="./vouchers")
H = "packages/supabase/src/hooks.ts"
p.replace_once(H, "import { createRewardsApi, type RewardsApi } from './rewards';", "import { createRewardsApi, type RewardsApi } from './rewards';\nimport { createVouchersApi } from './vouchers';", done_if="createVouchersApi }")
p.replace_once(H, "rewards: createRewardsApi(client), appearance:", "rewards: createRewardsApi(client), vouchers: createVouchersApi(client, getUserId), appearance:", done_if="vouchers: createVouchersApi")

# friendly errors
p.replace_once("packages/types/src/orderView.ts", "  const rules: readonly (readonly [RegExp, TranslationKey])[] = [\n",
"""  const rules: readonly (readonly [RegExp, TranslationKey])[] = [
    [/sold out/i, 'err.voucherSoldOut'],
    [/not enough coins/i, 'err.notEnoughCoins'],
    [/most of this voucher/i, 'err.voucherLimit'],
    [/your own voucher/i, 'err.ownVoucher'],
    [/voucher was already used/i, 'err.voucherUsed'],
    [/voucher has expired/i, 'err.voucherExpired'],
    [/only a vendor can do this/i, 'err.vendorsOnly'],
    [/voucher not found/i, 'err.notFound'],
""", done_if="err.voucherSoldOut")

# i18n
EN = "packages/i18n/src/messages/en.ts"; TH = "packages/i18n/src/messages/th.ts"
en = """  'voucher.catalogue': 'Catalogue',
  'voucher.ways': 'Ways to earn',
  'voucher.title': 'Vouchers',
  'voucher.empty': 'No vouchers right now',
  'voucher.emptyHelp': 'Vendors add vouchers you can claim with coins. Check back soon.',
  'voucher.price': '{{n}} coins',
  'voucher.claim': 'Claim',
  'voucher.claimed': 'Claimed. Show the code in store.',
  'voucher.left': '{{n}} left',
  'voucher.mine': 'Your vouchers',
  'voucher.expires': 'Use by {{date}}',
  'voucher.status.active': 'Ready to use',
  'voucher.status.redeemed': 'Used',
  'voucher.status.expired': 'Expired',
  'voucher.code': 'Code {{code}}',
  'voucher.waysEmpty': 'No ways to earn right now',
  'voucher.earnCoins': '+{{n}} coins',
  'voucher.earnXp': '+{{n}} XP',
  'voucher.earnOnce': 'Once',
  'voucher.earnDaily': 'Up to {{n}} a day',
  'voucher.earnHold': 'Coins arrive after {{n}} days',
  'voucher.vendor.new': 'New voucher',
  'voucher.vendor.edit': 'Edit voucher',
  'voucher.vendor.name': 'What the customer gets',
  'voucher.vendor.price': 'Price in coins',
  'voucher.vendor.stock': 'How many (leave empty for no limit)',
  'voucher.vendor.days': 'Days it stays valid after claiming',
  'voucher.vendor.active': 'Customers can claim it',
  'voucher.vendor.save': 'Save voucher',
  'voucher.vendor.saved': 'Saved.',
  'voucher.vendor.mine': 'Your vouchers',
  'voucher.vendor.none': 'You have no vouchers yet',
  'voucher.vendor.redeemTitle': 'Redeem a voucher',
  'voucher.vendor.redeemHelp': 'Type the code the customer shows you.',
  'voucher.vendor.redeemLabel': 'Customer code',
  'voucher.vendor.redeem': 'Redeem',
  'voucher.vendor.redeemed': 'Redeemed: {{title}}',
  'voucher.err.title': 'Write what the customer gets (up to 80 letters).',
  'voucher.err.price': 'The price must be a whole number of coins, 1 or more.',
  'voucher.err.stock': 'How many must be a whole number, or empty.',
  'voucher.err.days': 'Days must be a whole number from 1 to 365.',
  'err.voucherSoldOut': 'This voucher is sold out.',
  'err.notEnoughCoins': 'You do not have enough coins yet.',
  'err.voucherLimit': 'You already have the most of this voucher you can claim.',
  'err.ownVoucher': 'You cannot claim your own voucher.',
  'err.voucherUsed': 'This voucher was already used.',
  'err.voucherExpired': 'This voucher has expired.',
  'err.vendorsOnly': 'Only vendors can do this.',
"""
th = """  'voucher.catalogue': 'แคตตาล็อก',
  'voucher.ways': 'วิธีรับเหรียญ',
  'voucher.title': 'บัตรกำนัล',
  'voucher.empty': 'ตอนนี้ยังไม่มีบัตรกำนัล',
  'voucher.emptyHelp': 'ผู้ขายเพิ่มบัตรกำนัลที่คุณแลกด้วยเหรียญได้ แวะมาดูใหม่เร็วๆ นี้',
  'voucher.price': '{{n}} เหรียญ',
  'voucher.claim': 'แลก',
  'voucher.claimed': 'แลกแล้ว แสดงรหัสที่ร้าน',
  'voucher.left': 'เหลือ {{n}}',
  'voucher.mine': 'บัตรกำนัลของคุณ',
  'voucher.expires': 'ใช้ได้ถึง {{date}}',
  'voucher.status.active': 'พร้อมใช้',
  'voucher.status.redeemed': 'ใช้แล้ว',
  'voucher.status.expired': 'หมดอายุ',
  'voucher.code': 'รหัส {{code}}',
  'voucher.waysEmpty': 'ตอนนี้ยังไม่มีวิธีรับเหรียญ',
  'voucher.earnCoins': '+{{n}} เหรียญ',
  'voucher.earnXp': '+{{n}} XP',
  'voucher.earnOnce': 'ครั้งเดียว',
  'voucher.earnDaily': 'สูงสุด {{n}} ครั้งต่อวัน',
  'voucher.earnHold': 'เหรียญเข้าหลัง {{n}} วัน',
  'voucher.vendor.new': 'บัตรกำนัลใหม่',
  'voucher.vendor.edit': 'แก้ไขบัตรกำนัล',
  'voucher.vendor.name': 'สิ่งที่ลูกค้าจะได้รับ',
  'voucher.vendor.price': 'ราคาเป็นเหรียญ',
  'voucher.vendor.stock': 'จำนวน (เว้นว่างถ้าไม่จำกัด)',
  'voucher.vendor.days': 'ใช้ได้กี่วันหลังแลก',
  'voucher.vendor.active': 'ลูกค้าแลกได้',
  'voucher.vendor.save': 'บันทึกบัตรกำนัล',
  'voucher.vendor.saved': 'บันทึกแล้ว',
  'voucher.vendor.mine': 'บัตรกำนัลของคุณ',
  'voucher.vendor.none': 'คุณยังไม่มีบัตรกำนัล',
  'voucher.vendor.redeemTitle': 'ใช้บัตรกำนัล',
  'voucher.vendor.redeemHelp': 'พิมพ์รหัสที่ลูกค้าแสดงให้คุณดู',
  'voucher.vendor.redeemLabel': 'รหัสของลูกค้า',
  'voucher.vendor.redeem': 'ใช้บัตร',
  'voucher.vendor.redeemed': 'ใช้แล้ว: {{title}}',
  'voucher.err.title': 'เขียนสิ่งที่ลูกค้าจะได้รับ (ไม่เกิน 80 ตัวอักษร)',
  'voucher.err.price': 'ราคาต้องเป็นจำนวนเหรียญเต็ม ตั้งแต่ 1 ขึ้นไป',
  'voucher.err.stock': 'จำนวนต้องเป็นเลขเต็ม หรือเว้นว่าง',
  'voucher.err.days': 'จำนวนวันต้องเป็นเลขเต็มตั้งแต่ 1 ถึง 365',
  'err.voucherSoldOut': 'บัตรกำนัลนี้หมดแล้ว',
  'err.notEnoughCoins': 'เหรียญของคุณยังไม่พอ',
  'err.voucherLimit': 'คุณแลกบัตรกำนัลนี้ครบจำนวนที่แลกได้แล้ว',
  'err.ownVoucher': 'คุณแลกบัตรกำนัลของตัวเองไม่ได้',
  'err.voucherUsed': 'บัตรกำนัลนี้ถูกใช้แล้ว',
  'err.voucherExpired': 'บัตรกำนัลนี้หมดอายุแล้ว',
  'err.vendorsOnly': 'เฉพาะผู้ขายเท่านั้นที่ทำได้',
"""
p.replace_once(EN, "  'rewards.title': 'Rewards',\n", "  'rewards.title': 'Rewards',\n" + en, done_if="'voucher.catalogue'")
p.replace_once(TH, "  'rewards.title': ", th + "  'rewards.title': ", done_if="'voucher.catalogue'")

# Customer: Catalogue and Ways to earn
p.create("apps/customer/src/components/VoucherCatalogue.tsx", r"""import { useCallback, useState } from 'react';
import { useFocusEffect } from 'expo-router';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import type { ClaimView, VoucherView } from '@lelelolo/types';
import { Button, Card, EmptyState, QrCode, TranslatedText } from '@lelelolo/ui';
import { useApis } from '../state/session';

const dateText = (ms: number): string => new Date(ms).toLocaleDateString();

/** Rewards, Catalogue: vouchers from Vendors priced in coins, and the vouchers you already claimed with their code (shown as a QR for the Vendor to scan or type). */
export const VoucherCatalogue = ({ onChanged }: { onChanged: () => void }) => {
  const t = useT();
  const apis = useApis();
  const [vouchers, setVouchers] = useState<VoucherView[] | null>(null);
  const [claims, setClaims] = useState<ClaimView[]>([]);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const load = useCallback(async () => {
    if (!apis) return;
    const [v, c] = await Promise.all([apis.vouchers.catalogue(), apis.vouchers.myClaims()]);
    if (v.ok) setVouchers(v.data); else setError(v.message);
    if (c.ok) setClaims(c.data);
  }, [apis]);
  useFocusEffect(useCallback(() => { void load(); }, [load]));
  const claim = async (id: string) => {
    if (!apis) return;
    setBusy(id); setError(null); setMessage(null);
    const r = await apis.vouchers.claim(id);
    setBusy(null);
    if (r.ok) { setMessage(t('voucher.claimed')); onChanged(); await load(); } else setError(r.message);
  };
  return (
    <View style={{ gap: spacing.md }}>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {message ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.h3, color: colors.primaryInk }}>{message}</Text> : null}
      {claims.length > 0 ? <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('voucher.mine')}</Text> : null}
      {claims.map((c) => (
        <Card key={c.id}>
          <TranslatedText style={{ ...nativeText.h3 }} text={c.title} />
          {c.shopName !== '' ? <Text style={{ ...nativeText.bodyMuted }}>{c.shopName}</Text> : null}
          <Text style={{ ...nativeText.body }}>{t(`voucher.status.${c.status}`)} · {t('voucher.expires', { date: dateText(c.expiresAtMs) })}</Text>
          {c.status === 'active' ? (
            <View style={{ alignItems: 'center', gap: spacing.sm }}>
              <QrCode value={c.code} label={t('voucher.code', { code: c.code })} />
              <Text style={{ ...nativeText.h2 }}>{t('voucher.code', { code: c.code })}</Text>
            </View>
          ) : null}
        </Card>
      ))}
      {vouchers === null && !error ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {vouchers && vouchers.length === 0 ? <EmptyState title={t('voucher.empty')} help={t('voucher.emptyHelp')} /> : null}
      {vouchers?.map((v) => (
        <Card key={v.id}>
          <TranslatedText style={{ ...nativeText.h3 }} text={v.title} />
          {v.shopName !== '' ? <Text style={{ ...nativeText.bodyMuted }}>{v.shopName}</Text> : null}
          <Text style={{ ...nativeText.h2, color: colors.primaryInk }}>{t('voucher.price', { n: v.coinPrice })}</Text>
          {v.stock !== null ? <Text style={{ ...nativeText.caption }}>{t('voucher.left', { n: v.stock })}</Text> : null}
          <Button label={t('voucher.claim')} disabled={busy !== null} onPress={() => { void claim(v.id); }} />
        </Card>
      ))}
    </View>
  );
};
""")
p.create("apps/customer/src/components/WaysToEarn.tsx", r"""import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { humaniseAction, type WayToEarn } from '@lelelolo/types';
import { Card, EmptyState } from '@lelelolo/ui';
import { useApis } from '../state/session';

/** Rewards, Ways to earn (Grab IMG_5792): one card per active coin rule the Master set. */
export const WaysToEarn = () => {
  const t = useT();
  const apis = useApis();
  const [ways, setWays] = useState<WayToEarn[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.vouchers.waysToEarn().then((r) => { if (!alive) return; if (r.ok) setWays(r.data); else setError(r.message); });
    return () => { alive = false; };
  }, [apis]);
  return (
    <View style={{ gap: spacing.md }}>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {ways === null && !error ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {ways && ways.length === 0 ? <EmptyState title={t('voucher.waysEmpty')} /> : null}
      {ways?.map((w) => {
        const notes = [w.oncePerUser ? t('voucher.earnOnce') : null, w.dailyCap !== null ? t('voucher.earnDaily', { n: w.dailyCap }) : null, w.holdDays > 0 ? t('voucher.earnHold', { n: w.holdDays }) : null].filter((x): x is string => x !== null);
        return (
          <Card key={w.action}>
            <Text style={{ ...nativeText.h3 }}>{humaniseAction(w.action)}</Text>
            <Text style={{ ...nativeText.h2, color: colors.primaryInk }}>{[w.coins > 0 ? t('voucher.earnCoins', { n: w.coins }) : null, w.xp > 0 ? t('voucher.earnXp', { n: w.xp }) : null].filter(Boolean).join(' · ')}</Text>
            {notes.length > 0 ? <Text style={{ ...nativeText.caption }}>{notes.join(' · ')}</Text> : null}
          </Card>
        );
      })}
    </View>
  );
};
""")
p.rewrite("apps/customer/app/(tabs)/rewards.tsx", r"""import { useMemo, useState } from 'react';
import { View } from 'react-native';
import { asRewardsActions } from '@lelelolo/supabase';
import { useT } from '@lelelolo/i18n';
import { spacing } from '@lelelolo/tokens';
import { Chip, HandymanInviteCard, RewardsPanel, Screen } from '@lelelolo/ui';
import { VoucherCatalogue } from '../../src/components/VoucherCatalogue';
import { WaysToEarn } from '../../src/components/WaysToEarn';
import { useApis, useAuth } from '../../src/state/session';

type Tab = 'catalogue' | 'ways';

/** Rewards tab (Grab IMG_5791/5792): the coin balance, two toggles Catalogue and Ways to earn, then the picked list. */
export default function Rewards() {
  const t = useT();
  const apis = useApis();
  const { status } = useAuth();
  const [tab, setTab] = useState<Tab>('catalogue');
  const [version, setVersion] = useState(0);
  const actions = useMemo(() => (apis ? asRewardsActions(apis.rewards) : null), [apis]);
  return (
    <Screen scroll>
      {apis && actions && status === 'signed_in' ? (
        <>
          <RewardsPanel key={version} actions={actions} />
          <View style={{ flexDirection: 'row', gap: spacing.sm }}>
            <Chip label={t('voucher.catalogue')} selected={tab === 'catalogue'} onPress={() => setTab('catalogue')} />
            <Chip label={t('voucher.ways')} selected={tab === 'ways'} onPress={() => setTab('ways')} />
          </View>
          {tab === 'catalogue' ? <VoucherCatalogue onChanged={() => setVersion((v) => v + 1)} /> : <WaysToEarn />}
          <HandymanInviteCard create={(d) => apis.rewards.inviteHandyman(d)} list={() => apis.rewards.myHandymanInvites()} />
        </>
      ) : null}
    </Screen>
  );
}
""", "3bced6259a94bbee25237645c969a748c9030565", "VoucherCatalogue")

# Vendor: Vouchers screen
p.create("apps/vendor/app/vouchers.tsx", r"""import { useCallback, useState } from 'react';
import { useFocusEffect } from 'expo-router';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { emptyVoucherDraft, type VoucherDraft, type VoucherView } from '@lelelolo/types';
import { Button, Card, Screen, TextField, ToggleSwitch } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';

const draftOf = (v: VoucherView): VoucherDraft => ({ id: v.id, title: v.title, coinPrice: String(v.coinPrice), stock: v.stock === null ? '' : String(v.stock), validDays: String(v.validDays), active: v.active });

/** Vouchers (Release 1.5): make vouchers priced in coins and redeem the code a customer shows in store. */
export default function Vouchers() {
  const t = useT();
  const apis = useApis();
  const [list, setList] = useState<VoucherView[] | null>(null);
  const [draft, setDraft] = useState<VoucherDraft>(emptyVoucherDraft);
  const [code, setCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    if (!apis) return;
    const r = await apis.vouchers.mine();
    if (r.ok) setList(r.data); else setError(r.message);
  }, [apis]);
  useFocusEffect(useCallback(() => { void load(); }, [load]));
  const save = async () => {
    if (!apis) return;
    setBusy(true); setError(null); setMessage(null);
    const r = await apis.vouchers.save(draft);
    setBusy(false);
    if (r.ok) { setMessage(t('voucher.vendor.saved')); setDraft(emptyVoucherDraft); await load(); } else setError(r.message);
  };
  const redeem = async () => {
    if (!apis) return;
    setBusy(true); setError(null); setMessage(null);
    const r = await apis.vouchers.redeem(code);
    setBusy(false);
    if (r.ok) { setMessage(t('voucher.vendor.redeemed', { title: r.data.title })); setCode(''); } else setError(r.message);
  };
  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {message ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.h3, color: colors.primaryInk }}>{message}</Text> : null}
      <Card>
        <Text style={{ ...nativeText.h2 }}>{t('voucher.vendor.redeemTitle')}</Text>
        <Text style={{ ...nativeText.bodyMuted }}>{t('voucher.vendor.redeemHelp')}</Text>
        <TextField label={t('voucher.vendor.redeemLabel')} value={code} onChangeText={(v) => setCode(v.toUpperCase())} maxLength={10} />
        <Button label={t('voucher.vendor.redeem')} disabled={busy || code.trim().length < 10} onPress={() => { void redeem(); }} />
      </Card>
      <Card>
        <Text style={{ ...nativeText.h2 }}>{draft.id ? t('voucher.vendor.edit') : t('voucher.vendor.new')}</Text>
        <TextField label={t('voucher.vendor.name')} value={draft.title} onChangeText={(v) => setDraft({ ...draft, title: v })} maxLength={80} />
        <TextField label={t('voucher.vendor.price')} value={draft.coinPrice} keyboardType="number-pad" onChangeText={(v) => setDraft({ ...draft, coinPrice: v })} maxLength={6} />
        <TextField label={t('voucher.vendor.stock')} value={draft.stock} keyboardType="number-pad" onChangeText={(v) => setDraft({ ...draft, stock: v })} maxLength={6} />
        <TextField label={t('voucher.vendor.days')} value={draft.validDays} keyboardType="number-pad" onChangeText={(v) => setDraft({ ...draft, validDays: v })} maxLength={3} />
        <ToggleSwitch label={t('voucher.vendor.active')} value={draft.active} onValueChange={(v) => setDraft({ ...draft, active: v })} />
        <Button label={t('voucher.vendor.save')} disabled={busy} onPress={() => { void save(); }} />
      </Card>
      <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('voucher.vendor.mine')}</Text>
      {list && list.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('voucher.vendor.none')}</Text> : null}
      {list?.map((v) => (
        <Card key={v.id}>
          <Text style={{ ...nativeText.h3 }}>{v.title}</Text>
          <Text style={{ ...nativeText.body }}>{t('voucher.price', { n: v.coinPrice })}{v.stock !== null ? ` · ${t('voucher.left', { n: v.stock })}` : ''}</Text>
          <View><Button label={t('voucher.vendor.edit')} variant="secondary" onPress={() => setDraft(draftOf(v))} /></View>
        </Card>
      ))}
    </Screen>
  );
}
""")
p.replace_once("apps/vendor/app/_layout.tsx", "          <Stack.Screen name=\"rewards\" options={{ title: t('rewards.title') }} />\n", "          <Stack.Screen name=\"rewards\" options={{ title: t('rewards.title') }} />\n          <Stack.Screen name=\"vouchers\" options={{ title: t('voucher.title') }} />\n", done_if="name=\"vouchers\"")
p.replace_once("apps/vendor/app/(tabs)/account.tsx", "        <MenuRow icon=\"gift-outline\" label={t('rewards.title')} onPress={() => router.push('/rewards')} />\n", "        <MenuRow icon=\"gift-outline\" label={t('rewards.title')} onPress={() => router.push('/rewards')} />\n        <MenuRow icon=\"ticket-outline\" label={t('voucher.title')} onPress={() => router.push('/vouchers')} />\n", done_if="'/vouchers'")
p.apply()
