import type { SupabaseClient } from '@supabase/supabase-js';
import { translate } from '@lelelolo/i18n';
import { z } from 'zod';
import { InboxRowSchema, MessageRowSchema, toInboxItem, toMessageView, type InboxItem, type MessageView } from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

export const MAX_MESSAGE_LENGTH = 2000; // same limit as messages_body_len in 0003

const ConversationRow = z.object({ id: z.string().uuid(), order_id: z.string().uuid().nullable() });
export type ConversationView = { id: string; orderId: string | null };

export const createChatApi = (client: SupabaseClient) => ({
  /** Customers only: finds or opens the chat with a provider, before or without an order. */
  async openConversation(vendorId: string): Promise<ApiResult<string>> {
    const { data, error } = await client.rpc('open_conversation', { p_vendor: vendorId });
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  },

  async conversationForOrder(orderId: string): Promise<ApiResult<string | null>> {
    const { data, error } = await client.from('conversations').select('id').eq('order_id', orderId).maybeSingle();
    if (error) return failed(error);
    const row = z.object({ id: z.string().uuid() }).nullable().safeParse(data);
    return row.success ? ok(row.data?.id ?? null) : unexpected();
  },

  async listConversations(): Promise<ApiResult<ConversationView[]>> {
    const { data, error } = await client.from('conversations').select('id, order_id').order('id');
    if (error) return failed(error);
    const rows = z.array(ConversationRow).safeParse(data);
    return rows.success ? ok(rows.data.map((r) => ({ id: r.id, orderId: r.order_id }))) : unexpected();
  },
  /** The messages inbox: one row per chat, newest first, with the other side's shop name or first name, the last message and the unread count. */
  async inbox(): Promise<ApiResult<InboxItem[]>> {
    const { data, error } = await client.rpc('my_inbox');
    if (error) return failed(error);
    const rows = z.array(InboxRowSchema).safeParse(data);
    return rows.success ? ok(rows.data.map(toInboxItem)) : unexpected();
  },

  async listMessages(conversationId: string): Promise<ApiResult<MessageView[]>> {
    const { data, error } = await client.from('messages').select('*').eq('conversation_id', conversationId).order('created_at', { ascending: true }).limit(500);
    if (error) return failed(error);
    const rows = z.array(MessageRowSchema).safeParse(data);
    return rows.success ? ok(rows.data.map(toMessageView)) : unexpected();
  },

  async send(conversationId: string, senderId: string, body: string): Promise<ApiResult<MessageView>> {
    const text = body.trim();
    if (text.length === 0) return { ok: false, message: translate('err.typeMessage') };
    if (text.length > MAX_MESSAGE_LENGTH) return { ok: false, message: translate('chat.tooLong', { n: MAX_MESSAGE_LENGTH }) };
    const { data, error } = await client.from('messages').insert({ conversation_id: conversationId, sender_id: senderId, body: text }).select('*').single();
    if (error) return failed(error);
    const row = MessageRowSchema.safeParse(data);
    return row.success ? ok(toMessageView(row.data)) : unexpected();
  },

  /** Sends a photo that is already uploaded to the chat folder, with an optional caption. */
  async sendImage(conversationId: string, senderId: string, path: string, caption = ''): Promise<ApiResult<MessageView>> {
    const text = caption.trim();
    if (text.length > MAX_MESSAGE_LENGTH) return { ok: false, message: translate('chat.tooLong', { n: MAX_MESSAGE_LENGTH }) };
    const { data, error } = await client.from('messages').insert({ conversation_id: conversationId, sender_id: senderId, body: text, image_path: path }).select('*').single();
    if (error) return failed(error);
    const row = MessageRowSchema.safeParse(data);
    return row.success ? ok(toMessageView(row.data)) : unexpected();
  },

  async markRead(conversationId: string, userId: string): Promise<void> {
    await client.from('conversation_members').update({ last_read_at: new Date().toISOString() }).eq('conversation_id', conversationId).eq('user_id', userId);
  },

  /** Calls onMessage for every new message in this chat. Returns the function that stops listening. */
  subscribe(conversationId: string, onMessage: (m: MessageView) => void): () => void {
    const channel = client
      .channel(`chat-${conversationId}-${Math.random().toString(36).slice(2)}`)
      .on('postgres_changes', { event: 'INSERT', schema: 'public', table: 'messages', filter: `conversation_id=eq.${conversationId}` }, (payload) => {
        const row = MessageRowSchema.safeParse(payload.new);
        if (row.success) onMessage(toMessageView(row.data));
      })
      .subscribe();
    return () => { void client.removeChannel(channel); };
  },
});
export type ChatApi = ReturnType<typeof createChatApi>;
