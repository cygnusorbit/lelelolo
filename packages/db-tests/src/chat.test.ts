import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const openChat = async (): Promise<string> => (await as<{ id: string }>(db, ID.custA, `select public.open_conversation('${ID.vendorA}') as id`))[0]!.id;
const send = (who: string, conv: string, cols: string, vals: string) =>
  as(db, who, `insert into messages (conversation_id, sender_id, ${cols}) values ('${conv}', '${who}', ${vals}) returning id`);

describe('chat photos (several per message)', () => {
  it('keeps up to four photos in order and uses the first as the preview picture', async () => {
    const conv = await openChat();
    await send(ID.custA, conv, 'body, image_paths', `'look', array['${conv}/a.jpg','${conv}/b.jpg','${conv}/c.jpg']`);
    const [m] = await as<{ image_path: string; image_paths: string[] }>(db, ID.vendorA, `select image_path, image_paths from messages where body = 'look'`);
    expect(m!.image_paths).toEqual([`${conv}/a.jpg`, `${conv}/b.jpg`, `${conv}/c.jpg`]);
    expect(m!.image_path).toBe(`${conv}/a.jpg`);
  });
  it('allows photos with no text, and refuses more than four', async () => {
    const conv = await openChat();
    await send(ID.custA, conv, `body, image_paths`, `'', array['${conv}/a.jpg']`);
    const five = Array.from({ length: 5 }, (_, i) => `'${conv}/p${i}.jpg'`).join(',');
    expect(await errorOf(db, ID.custA, `insert into messages (conversation_id, sender_id, body, image_paths) values ('${conv}', '${ID.custA}', 'x', array[${five}])`)).toMatch(/messages_image_paths_max/);
  });
  it('refuses a photo from another chat or with a odd name, and an empty message with no photo', async () => {
    const conv = await openChat();
    const other = '00000000-0000-0000-0000-0000000000ff';
    expect(await errorOf(db, ID.custA, `insert into messages (conversation_id, sender_id, body, image_paths) values ('${conv}', '${ID.custA}', 'x', array['${other}/a.jpg'])`)).toMatch(/invalid photo path/);
    expect(await errorOf(db, ID.custA, `insert into messages (conversation_id, sender_id, body, image_paths) values ('${conv}', '${ID.custA}', 'x', array['${conv}/../a.jpg'])`)).toMatch(/invalid photo path/);
    expect(await errorOf(db, ID.custA, `insert into messages (conversation_id, sender_id, body) values ('${conv}', '${ID.custA}', '')`)).toMatch(/messages_body_len/);
  });
  it('old single-photo messages still work', async () => {
    const conv = await openChat();
    await send(ID.custA, conv, 'body, image_path', `'old', '${conv}/o.jpg'`);
    expect((await as<{ image_paths: string[] }>(db, ID.vendorA, 'select image_paths from messages where body = \'old\''))[0]!.image_paths).toEqual([]);
  });
});

describe('read receipts', () => {
  it('shows the other side when they last read, to members only', async () => {
    const conv = await openChat();
    const seenBy = (who: string) => as<{ s: string | null }>(db, who, `select public.chat_seen('${conv}') as s`);
    expect((await seenBy(ID.custA))[0]!.s).toBeNull();
    const before = Date.now() - 1000;
    await as(db, ID.vendorA, `update conversation_members set last_read_at = '2020-01-01T00:00:00Z' where conversation_id = '${conv}' and user_id = '${ID.vendorA}'`);
    const at = Date.parse((await seenBy(ID.custA))[0]!.s as string);
    // The phone's own time (here 2020) is ignored: the server stamps its own clock.
    expect(at).toBeGreaterThan(before);
    expect(at).toBeLessThan(Date.now() + 1000);
    expect((await seenBy(ID.vendorA))[0]!.s).toBeNull();
    expect(await errorOf(db, ID.custA2, `select public.chat_seen('${conv}')`)).toMatch(/not your chat/);
    expect(await errorOf(db, 'anon', `select public.chat_seen('${conv}')`)).toBeTruthy();
  });
  it('a person cannot change the other side\'s read time', async () => {
    const conv = await openChat();
    await as(db, ID.custA, `update conversation_members set last_read_at = now() where conversation_id = '${conv}' and user_id = '${ID.vendorA}'`);
    expect((await as<{ last_read_at: string | null }>(db, ID.vendorA, `select last_read_at from conversation_members where user_id = '${ID.vendorA}'`))[0]!.last_read_at).toBeNull();
  });
});
