import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createOrdersApi } from './orders';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const fake = (answer: { data?: unknown; error?: { message: string } }) => {
  const done = Promise.resolve({ data: answer.data ?? null, error: answer.error ?? null });
  const rpc = vi.fn(() => done);
  const eq = vi.fn(() => ({ maybeSingle: () => done }));
  const from = vi.fn(() => ({ select: () => ({ eq }) }));
  return { api: createOrdersApi({ rpc, from } as unknown as SupabaseClient), rpc, from, eq };
};

describe('Address details api', () => {
  it('reads the details, and null when there are none', async () => {
    const f = fake({ data: { details: 'Tower B' } });
    expect(await f.api.address(ID)).toEqual({ ok: true, data: 'Tower B' });
    expect(f.from).toHaveBeenCalledWith('order_address');
    expect(f.eq).toHaveBeenCalledWith('order_id', ID);
    expect(await fake({}).api.address(ID)).toEqual({ ok: true, data: null });
  });
  it('saves through the database function and shows its refusal in plain words', async () => {
    const f = fake({});
    expect(await f.api.setAddress(ID, 'Tower B')).toEqual({ ok: true, data: true });
    expect(f.rpc).toHaveBeenCalledWith('set_order_address', { p_order: ID, p_details: 'Tower B' });
    expect(await fake({ error: { message: 'the address details can no longer change' } }).api.setAddress(ID, 'x')).toMatchObject({ ok: false, message: expect.stringContaining('on its way') });
  });
});
