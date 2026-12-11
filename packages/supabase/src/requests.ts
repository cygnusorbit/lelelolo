import type { SupabaseClient } from '@supabase/supabase-js';
import { messageText, translate } from '@lelelolo/i18n';
import { z } from 'zod';
import {
  AnswerSchema, NewRequestSchema, OfferRowSchema, OpenRequestRowSchema, RequestRowSchema, createRequestRpcArgs, toOfferView, toOpenRequestView, toRequestView,
  type NewRequest, type OpenRequestView, type RequestOfferView, type RequestView,
} from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** Request now. The database decides who sees what; this calls it and tidies the answers. */
export const createRequestsApi = (client: SupabaseClient) => ({
  // ----- customer -----
  async createRequest(input: NewRequest): Promise<ApiResult<string>> {
    const parsed = NewRequestSchema.safeParse(input);
    if (!parsed.success) return { ok: false, message: messageText(parsed.error.issues[0]?.message, 'validation.checkRequest') };
    const { data, error } = await client.rpc('create_request', createRequestRpcArgs(parsed.data));
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  },

  async getRequest(id: string): Promise<ApiResult<RequestView | null>> {
    const { data, error } = await client.from('service_requests').select('id, category_id, note, budget_minor, payment_method, status, order_id, created_at, expires_at').eq('id', id).maybeSingle();
    if (error) return failed(error);
    if (data === null) return ok(null);
    const row = RequestRowSchema.safeParse(data);
    return row.success ? ok(toRequestView(row.data)) : unexpected();
  },

  /** The signed-in customer's own requests, newest first. */
  async listMyRequests(customerId: string): Promise<ApiResult<RequestView[]>> {
    const { data, error } = await client.from('service_requests').select('id, category_id, note, budget_minor, payment_method, status, order_id, created_at, expires_at').eq('customer_id', customerId).order('created_at', { ascending: false }).limit(50);
    if (error) return failed(error);
    const rows = z.array(RequestRowSchema).safeParse(data);
    return rows.success ? ok(rows.data.map(toRequestView)) : unexpected();
  },

  async offersFor(requestId: string): Promise<ApiResult<RequestOfferView[]>> {
    const { data, error } = await client.rpc('request_offers_for', { p_request: requestId });
    if (error) return failed(error);
    const rows = z.array(OfferRowSchema).safeParse(data);
    return rows.success ? ok(rows.data.map(toOfferView)) : unexpected();
  },

  /** Picks one offer. Resolves to the new order's id. */
  async chooseOffer(offerId: string): Promise<ApiResult<string>> {
    const { data, error } = await client.rpc('choose_request_offer', { p_offer: offerId });
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  },

  async cancelRequest(requestId: string): Promise<ApiResult<null>> {
    const { error } = await client.rpc('cancel_request', { p_request: requestId });
    return error ? failed(error) : ok(null);
  },

  // ----- provider -----
  async openForVendor(): Promise<ApiResult<OpenRequestView[]>> {
    const { data, error } = await client.rpc('open_requests_for_vendor');
    if (error) return failed(error);
    const rows = z.array(OpenRequestRowSchema).safeParse(data);
    return rows.success ? ok(rows.data.map(toOpenRequestView)) : unexpected();
  },

  async respond(requestId: string, priceMinor: number, etaMinutes: number): Promise<ApiResult<string>> {
    const parsed = AnswerSchema.safeParse({ priceMinor, etaMinutes });
    if (!parsed.success) return { ok: false, message: messageText(parsed.error.issues[0]?.message, 'validation.checkPriceTime') };
    const { data, error } = await client.rpc('respond_to_request', { p_request: requestId, p_price_minor: parsed.data.priceMinor, p_eta_minutes: parsed.data.etaMinutes });
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  },

  async withdraw(offerId: string): Promise<ApiResult<null>> {
    const { error } = await client.rpc('withdraw_request_offer', { p_offer: offerId });
    return error ? failed(error) : ok(null);
  },

  /** Calls onChange when this request or its offers change. Returns the function that stops listening. */
  subscribe(requestId: string, onChange: () => void): () => void {
    const channel = client
      .channel(`request-${requestId}-${Math.random().toString(36).slice(2)}`)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'request_offers', filter: `request_id=eq.${requestId}` }, onChange)
      .on('postgres_changes', { event: '*', schema: 'public', table: 'service_requests', filter: `id=eq.${requestId}` }, onChange)
      .subscribe();
    return () => { void client.removeChannel(channel); };
  },
});
export type RequestsApi = ReturnType<typeof createRequestsApi>;
