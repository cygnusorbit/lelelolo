import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { SupabaseClient } from '@supabase/supabase-js';
import type { MessageView, OrderView } from '@lelelolo/types';
import { createChatApi, type ChatApi } from './chat';
import { createOrdersApi, type OrderDetail, type OrdersApi } from './orders';

export type Apis = { orders: OrdersApi; chat: ChatApi };

/** The data hooks both apps use. `client` is null while Supabase is not configured: hooks then stay empty. */
export const createDataHooks = (getClient: () => SupabaseClient | null, getUserId: () => string | null) => {
  const useApis = (): Apis | null => {
    const client = getClient();
    return useMemo(() => (client ? { orders: createOrdersApi(client), chat: createChatApi(client) } : null), [client]);
  };

  /** All orders I can see, refreshed live. */
  const useOrders = () => {
    const apis = useApis();
    const [orders, setOrders] = useState<OrderView[] | null>(null);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const r = await apis.orders.listOrders();
      if (r.ok) { setOrders(r.data); setError(null); } else setError(r.message);
    }, [apis]);
    useEffect(() => {
      void reload();
      return apis ? apis.orders.subscribe(() => { void reload(); }) : undefined;
    }, [apis, reload]);
    return { orders, error, reload, configured: apis !== null };
  };

  /** One order with its items, extra charges and chat id, refreshed live. */
  const useOrderDetail = (orderId: string) => {
    const apis = useApis();
    const [detail, setDetail] = useState<OrderDetail | null>(null);
    const [conversationId, setConversationId] = useState<string | null>(null);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const [d, c] = await Promise.all([apis.orders.getOrder(orderId), apis.chat.conversationForOrder(orderId)]);
      if (d.ok) { setDetail(d.data); setError(null); } else setError(d.message);
      if (c.ok) setConversationId(c.data);
    }, [apis, orderId]);
    useEffect(() => {
      void reload();
      return apis ? apis.orders.subscribe(() => { void reload(); }) : undefined;
    }, [apis, reload]);
    return { detail, conversationId, error, reload };
  };

  /** Messages of one chat: loads history, adds new ones live, and sends as me. */
  const useChat = (conversationId: string) => {
    const apis = useApis();
    const userId = getUserId();
    const [messages, setMessages] = useState<MessageView[]>([]);
    const [error, setError] = useState<string | null>(null);
    const seen = useRef(new Set<string>());
    const add = useCallback((m: MessageView) => {
      if (seen.current.has(m.id)) return;
      seen.current.add(m.id);
      setMessages((list) => [...list, m].sort((a, b) => a.createdAtMs - b.createdAtMs));
    }, []);
    useEffect(() => {
      if (!apis) return;
      let alive = true;
      seen.current = new Set();
      setMessages([]);
      const stop = apis.chat.subscribe(conversationId, add);
      void apis.chat.listMessages(conversationId).then((r) => {
        if (!alive) return;
        if (r.ok) r.data.forEach(add); else setError(r.message);
      });
      if (userId) void apis.chat.markRead(conversationId, userId);
      return () => { alive = false; stop(); };
    }, [apis, conversationId, userId, add]);
    /** Resolves to an error message, or null when sent. */
    const send = useCallback(async (text: string): Promise<string | null> => {
      if (!apis || !userId) return 'Please sign in first';
      const r = await apis.chat.send(conversationId, userId, text);
      if (!r.ok) return r.message;
      add(r.data);
      return null;
    }, [apis, userId, conversationId, add]);
    return { messages, send, error, userId };
  };

  return { useApis, useOrders, useOrderDetail, useChat };
};
