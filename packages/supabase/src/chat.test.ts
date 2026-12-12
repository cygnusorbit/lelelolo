import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createChatApi } from './chat';

const C = '123e4567-e89b-12d3-a456-426614174001';
const U = '123e4567-e89b-12d3-a456-426614174002';
const row = { id: C, conversation_id: C, sender_id: U, body: 'look', created_at: '2026-12-12T01:00:00Z', image_path: `${C}/a.jpg`, image_paths: [`${C}/a.jpg`, `${C}/b.jpg`] };

const insertClient = () => {
  const insert = vi.fn();
  const client = { from: () => ({ insert: (v: unknown) => { insert(v); return { select: () => ({ single: () => Promise.resolve({ data: row, error: null }) }) }; } }) } as unknown as SupabaseClient;
  return { client, insert };
};
const rpcClient = (data: unknown, error: { message: string } | null = null) => {
  const spy = vi.fn();
  const client = { rpc: (n: string, a?: unknown) => { spy(n, a); return Promise.resolve({ data, error }); } } as unknown as SupabaseClient;
  return { client, spy };
};

describe('sendImages', () => {
  it('sends the photos in order with the caption, and reads the message back with all of them', async () => {
    const { client, insert } = insertClient();
    const r = await createChatApi(client).sendImages(C, U, [`${C}/a.jpg`, `${C}/b.jpg`], '  look  ');
    expect(insert).toHaveBeenCalledWith({ conversation_id: C, sender_id: U, body: 'look', image_paths: [`${C}/a.jpg`, `${C}/b.jpg`] });
    expect(r.ok && r.data.imagePaths).toEqual([`${C}/a.jpg`, `${C}/b.jpg`]);
  });
  it('refuses nothing to send and more than four photos, before calling the server', async () => {
    const { client, insert } = insertClient();
    const api = createChatApi(client);
    expect((await api.sendImages(C, U, [])).ok).toBe(false);
    expect((await api.sendImages(C, U, ['1', '2', '3', '4', '5'])).ok).toBe(false);
    expect(insert).not.toHaveBeenCalled();
  });
});

describe('seenAt', () => {
  it('reads when the other person last read the chat, or null', async () => {
    const a = rpcClient('2026-12-12T01:00:00Z');
    const r = await createChatApi(a.client).seenAt(C);
    expect(a.spy).toHaveBeenCalledWith('chat_seen', { p_conversation: C });
    expect(r).toEqual({ ok: true, data: Date.parse('2026-12-12T01:00:00Z') });
    expect(await createChatApi(rpcClient(null).client).seenAt(C)).toEqual({ ok: true, data: null });
  });
  it('fails on a bad answer or an error', async () => {
    expect((await createChatApi(rpcClient(5).client).seenAt(C)).ok).toBe(false);
    expect((await createChatApi(rpcClient(null, { message: 'this is not your chat' }).client).seenAt(C)).ok).toBe(false);
  });
});

describe('live', () => {
  const fakeChannel = () => {
    const handlers: Record<string, () => void> = {};
    let statusCallback: (s: string) => void = () => undefined;
    let presence: Record<string, { typing?: boolean }[]> = {};
    const channel = {
      on: (type: string, filter: { event: string }, cb: () => void) => { handlers[`${type}:${filter.event}`] = cb; return channel; },
      subscribe: (cb: (s: string) => void) => { statusCallback = cb; return channel; },
      presenceState: () => presence,
      track: vi.fn(() => Promise.resolve('ok')),
      send: vi.fn(() => Promise.resolve('ok')),
    };
    const options = vi.fn();
    const removeChannel = vi.fn(() => Promise.resolve('ok'));
    const client = { channel: (name: string, o: unknown) => { options(name, o); return channel; }, removeChannel } as unknown as SupabaseClient;
    return { client, channel, handlers, options, removeChannel, subscribed: () => statusCallback('SUBSCRIBED'), setPresence: (p: typeof presence) => { presence = p; } };
  };

  it('shows typing only for the other person, shares mine, and announces "seen"', () => {
    const f = fakeChannel();
    const onTyping = vi.fn(); const onSeen = vi.fn();
    const live = createChatApi(f.client).live(C, U, { onTyping, onSeen });
    expect(f.options).toHaveBeenCalledWith(`chat-live-${C}`, { config: { presence: { key: U }, broadcast: { self: false } } });
    live.setTyping(true); // not joined yet: nothing is sent
    expect(f.channel.track).not.toHaveBeenCalled();
    f.subscribed();
    expect(f.channel.track).toHaveBeenLastCalledWith({ typing: false });
    live.setTyping(true);
    expect(f.channel.track).toHaveBeenLastCalledWith({ typing: true });
    f.setPresence({ [U]: [{ typing: true }], other: [{ typing: false }] });
    f.handlers['presence:sync']!();
    expect(onTyping).toHaveBeenLastCalledWith(false); // my own typing does not count
    f.setPresence({ [U]: [{ typing: false }], other: [{ typing: true }] });
    f.handlers['presence:sync']!();
    expect(onTyping).toHaveBeenLastCalledWith(true);
    f.handlers['broadcast:seen']!();
    expect(onSeen).toHaveBeenCalledTimes(1);
    live.announceSeen();
    expect(f.channel.send).toHaveBeenCalledWith({ type: 'broadcast', event: 'seen', payload: {} });
  });
  it('stops cleanly', () => {
    const f = fakeChannel();
    const live = createChatApi(f.client).live(C, U, { onTyping: vi.fn(), onSeen: vi.fn() });
    f.subscribed();
    live.stop();
    expect(f.removeChannel).toHaveBeenCalledTimes(1);
    live.setTyping(true); live.announceSeen(); // after stopping nothing more is sent
    expect(f.channel.send).not.toHaveBeenCalled();
  });
});
