import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });
const KEY = 'sk-test-0123456789abcdefghijWXYZ';
const status = () => as<{ service: string; model: string; key_set: boolean; key_last4: string | null; active: boolean }>(db, ID.master, 'select * from public.translation_status()');
const server = async () => {
  await db.exec(`reset role; set role service_role`);
  try { return (await db.query<{ r: { service: string; model: string; key: string } | null }>('select public.ai_service_for_server() as r')).rows[0]!.r; } finally { await db.exec('reset role'); }
};

describe('translation service and key', () => {
  it('starts with Claude active and no key', async () => {
    expect(await status()).toEqual([
      { service: 'claude', model: 'claude-haiku-5-5', key_set: false, key_last4: null, active: true },
      { service: 'openai', model: 'gpt-4o-mini', key_set: false, key_last4: null, active: false },
    ]);
    expect(await server()).toBeNull();
  });
  it('the Master saves a key; the status shows only the last 4 letters and the server can read it', async () => {
    await as(db, ID.master, `select public.save_translation_key('claude', '${KEY}')`);
    const s = await status();
    expect(s[0]).toMatchObject({ service: 'claude', key_set: true, key_last4: 'WXYZ' });
    expect(JSON.stringify(s)).not.toContain(KEY);
    expect(await server()).toEqual({ service: 'claude', model: 'claude-haiku-5-5', key: KEY });
    await as(db, ID.master, `select public.save_translation_key('claude', '${KEY.replace('WXYZ', 'ABCD')}')`);
    expect((await status())[0]).toMatchObject({ key_last4: 'ABCD' });
  });
  it('choosing another service makes only that one active, and the key follows it', async () => {
    await as(db, ID.master, `select public.save_translation_key('openai', '${KEY}')`);
    expect(await server()).toBeNull();
    await as(db, ID.master, `select public.set_translation_service('openai', 'gpt-4o')`);
    expect((await status()).map((x) => [x.service, x.active, x.model])).toEqual([['claude', false, 'claude-haiku-5-5'], ['openai', true, 'gpt-4o']]);
    expect(await server()).toEqual({ service: 'openai', model: 'gpt-4o', key: KEY });
  });
  it('removing a key clears it everywhere', async () => {
    await as(db, ID.master, `select public.save_translation_key('claude', '${KEY}')`);
    await as(db, ID.master, `select public.remove_translation_key('claude')`);
    expect((await status())[0]).toMatchObject({ key_set: false, key_last4: null });
    expect(await server()).toBeNull();
    expect((await db.query('select count(*)::int as n from vault.secrets')).rows[0]).toEqual({ n: 0 });
  });
  it('refuses anything that is not a key, an unknown service and a bad model name', async () => {
    expect(await errorOf(db, ID.master, `select public.save_translation_key('claude', 'short')`)).toContain('does not look like a key');
    expect(await errorOf(db, ID.master, `select public.save_translation_key('claude', 'has a space in it 0123456789')`)).toContain('does not look like a key');
    expect(await errorOf(db, ID.master, `select public.save_translation_key('deepl', '${KEY}')`)).toContain('unknown service');
    expect(await errorOf(db, ID.master, `select public.set_translation_service('claude', 'bad model;drop')`)).toContain('not valid');
  });
  it('only the Master can see or change anything, and nobody but the server can read a key', async () => {
    await as(db, ID.master, `select public.save_translation_key('claude', '${KEY}')`);
    for (const who of [ID.staffA, ID.vendorA, ID.custA, 'anon']) {
      for (const call of ['select * from public.translation_status()', `select public.save_translation_key('claude', '${KEY}')`, `select public.remove_translation_key('claude')`, `select public.set_translation_service('openai')`]) {
        expect(await errorOf(db, who, call), `${who} ${call}`).not.toBeNull();
      }
      expect(await errorOf(db, who, 'select public.ai_service_for_server()'), `${who} server`).toContain('permission denied');
      expect(await errorOf(db, who, 'select * from translation_services'), `${who} table`).toContain('permission denied');
    }
    expect(await errorOf(db, ID.master, 'select public.ai_service_for_server()')).toContain('permission denied');
    expect(await errorOf(db, ID.master, 'select * from vault.decrypted_secrets')).not.toBeNull();
  });
});
