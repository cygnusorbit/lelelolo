import type { SupabaseClient } from '@supabase/supabase-js';
import { messageText, translate } from '@lelelolo/i18n';
import { z } from 'zod';
import {
  activeTimeZone, ExtraRowSchema, OrderItemRowSchema, OrderPeopleRowSchema, OrderRowSchema, PlaceOrderInputSchema, ScheduleSlotSchema, placeOrderRpcArgs,
  toExtraView, toItemView, toOrderPeopleView, toOrderView,
  type ExtraView, type OrderItemView, type OrderPeopleView, type OrderStatus, type OrderView, type PlaceOrderInput, type ScheduleSlot, type TimeRange,
} from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

export type OrderDetail = { order: OrderView; items: OrderItemView[]; extras: ExtraView[] };
export type OfferView = { id: string; title: string; priceMinor: number; durationMinutes: number | undefined };
export type BookingInfo = { shopName: string; schedule: ScheduleSlot[]; timeZone: string };

const OfferRow = z.object({ id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), duration_minutes: z.number().int().nullable() });
const VendorBookingRow = z.object({ shop_name: z.string(), schedule: z.array(ScheduleSlotSchema), franchises: z.object({ timezone: z.string() }).nullable() });
const BusyRow = z.object({ start_at: z.string(), end_at: z.string() });
const AddressRow = z.object({ details: z.string() });

/** Everything the apps do with orders. The database enforces the rules; this only calls it and tidies the answers. */
export const createOrdersApi = (client: SupabaseClient) => ({
  async placeOrder(input: PlaceOrderInput): Promise<ApiResult<string>> {
    const parsed = PlaceOrderInputSchema.safeParse(input);
    if (!parsed.success) return { ok: false, message: messageText(parsed.error.issues[0]?.message, 'validation.checkOrder') };
    const { data, error } = await client.rpc('place_order', placeOrderRpcArgs(parsed.data));
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  },

  async listOrders(): Promise<ApiResult<OrderView[]>> {
    const { data, error } = await client.from('orders').select('*, franchises(timezone)').order('created_at', { ascending: false }).limit(100);
    if (error) return failed(error);
    const rows = z.array(OrderRowSchema).safeParse(data);
    return rows.success ? ok(rows.data.map(toOrderView)) : unexpected();
  },

  async getOrder(id: string): Promise<ApiResult<OrderDetail>> {
    const [o, i, e] = await Promise.all([
      client.from('orders').select('*, franchises(timezone)').eq('id', id).maybeSingle(),
      client.from('order_items').select('*').eq('order_id', id),
      client.from('order_extras').select('*').eq('order_id', id).order('created_at', { ascending: true }),
    ]);
    const err = o.error ?? i.error ?? e.error;
    if (err) return failed(err);
    const order = OrderRowSchema.safeParse(o.data);
    const items = z.array(OrderItemRowSchema).safeParse(i.data);
    const extras = z.array(ExtraRowSchema).safeParse(e.data);
    if (!order.success || !items.success || !extras.success) return unexpected();
    return ok({ order: toOrderView(order.data), items: items.data.map(toItemView), extras: extras.data.map(toExtraView) });
  },

  /** Vendor: give an accepted order to a Team driver, or pass null to do it yourself (migration 0048). */
  async assign(orderId: string, driverId: string | null): Promise<ApiResult<true>> {
    const { error } = await client.rpc('assign_order', { p_order: orderId, p_driver: driverId });
    return error ? failed(error) : ok(true);
  },

  /** The driver on an order, for the customer, vendor and driver; the customer's name, for the driver only. */
  async people(orderId: string): Promise<ApiResult<OrderPeopleView>> {
    const { data, error } = await client.rpc('order_people', { p_order: orderId });
    if (error) return failed(error);
    const parsed = OrderPeopleRowSchema.safeParse(data);
    return parsed.success ? ok(toOrderPeopleView(parsed.data)) : unexpected();
  },

  /** The Address details of a delivery (migration 0119), or null when there are none or this person may not see them. */
  async address(orderId: string): Promise<ApiResult<string | null>> {
    const { data, error } = await client.from('order_address').select('details').eq('order_id', orderId).maybeSingle();
    if (error) return failed(error);
    if (data === null) return ok(null);
    const row = AddressRow.safeParse(data);
    return row.success ? ok(row.data.details) : unexpected();
  },

  /** Customer: write, change or (with empty text) remove the Address details. */
  async setAddress(orderId: string, details: string): Promise<ApiResult<true>> {
    const { error } = await client.rpc('set_order_address', { p_order: orderId, p_details: details });
    return error ? failed(error) : ok(true);
  },

  async setStatus(orderId: string, status: OrderStatus): Promise<ApiResult<true>> {
    const { data, error } = await client.from('orders').update({ status }).eq('id', orderId).select('id');
    if (error) return failed(error);
    return data && data.length > 0 ? ok(true) : { ok: false, message: translate('err.cannotChangeOrder') };
  },

  async proposeExtra(orderId: string, description: string, amountMinor: number): Promise<ApiResult<true>> {
    const text = description.trim();
    if (text.length < 1 || text.length > 200) return { ok: false, message: translate('err.describeExtra') };
    if (!Number.isInteger(amountMinor) || amountMinor <= 0) return { ok: false, message: translate('err.amountAboveZero') };
    const { error } = await client.from('order_extras').insert({ order_id: orderId, description: text, amount_minor: amountMinor });
    return error ? failed(error) : ok(true);
  },

  async decideExtra(extraId: string, decision: 'approved' | 'declined'): Promise<ApiResult<true>> {
    const { data, error } = await client.from('order_extras').update({ status: decision }).eq('id', extraId).select('id');
    if (error) return failed(error);
    return data && data.length > 0 ? ok(true) : { ok: false, message: translate('err.cannotAnswerExtra') };
  },

  async listOffers(vendorId: string): Promise<ApiResult<OfferView[]>> {
    const { data, error } = await client.from('offers').select('id, title, price_minor, duration_minutes').eq('vendor_id', vendorId).eq('active', true).order('title');
    if (error) return failed(error);
    const rows = z.array(OfferRow).safeParse(data);
    return rows.success ? ok(rows.data.map((r) => ({ id: r.id, title: r.title, priceMinor: r.price_minor, durationMinutes: r.duration_minutes ?? undefined }))) : unexpected();
  },

  async getBookingInfo(vendorId: string): Promise<ApiResult<BookingInfo>> {
    const { data, error } = await client.from('vendors').select('shop_name, schedule, franchises(timezone)').eq('id', vendorId).maybeSingle();
    if (error) return failed(error);
    const row = VendorBookingRow.safeParse(data);
    return row.success ? ok({ shopName: row.data.shop_name, schedule: row.data.schedule, timeZone: row.data.franchises?.timezone ?? activeTimeZone() }) : unexpected();
  },

  async busySlots(vendorId: string, fromMs: number, toMs: number): Promise<ApiResult<TimeRange[]>> {
    const { data, error } = await client.rpc('vendor_busy_slots', { p_vendor: vendorId, p_from: new Date(fromMs).toISOString(), p_to: new Date(toMs).toISOString() });
    if (error) return failed(error);
    const rows = z.array(BusyRow).safeParse(data);
    return rows.success ? ok(rows.data.map((r) => ({ startMs: Date.parse(r.start_at), endMs: Date.parse(r.end_at) }))) : unexpected();
  },

  /** Calls onChange whenever an order or an extra charge you can see changes. Returns the function that stops listening. */
  subscribe(onChange: () => void): () => void {
    const channel = client
      .channel(`orders-${Math.random().toString(36).slice(2)}`)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'orders' }, onChange)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'order_extras' }, onChange)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'order_photos' }, onChange)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'order_address' }, onChange)
      .subscribe();
    return () => { void client.removeChannel(channel); };
  },
});
export type OrdersApi = ReturnType<typeof createOrdersApi>;
