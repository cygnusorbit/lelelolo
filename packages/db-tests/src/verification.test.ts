import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const rows = async <T,>(sql: string): Promise<T[]> => (await db.query<T>(sql)).rows;
const verified = async (id: string = ID.vendorA) => (await rows<{ verified: boolean }>(`select verified from vendors where id = '${id}'`))[0]?.verified;
const require_ = (docs: string, en = 'null', th = 'null', privacy = 'standard') =>
  as(db, ID.master, `select public.set_category_requirements('${ID.cat}', ${docs}, ${en}, ${th}, '${privacy}')`);
const send = (who: string, label: string, file = 'licence.jpg') => errorOf(db, who, `select public.submit_vendor_document('${label}', '${who}/${file}')`);
const docId = async (label: string, vendor: string = ID.vendorA) => (await rows<{ id: string }>(`select id from vendor_documents where vendor_id = '${vendor}' and label = '${label}'`))[0]?.id ?? '';

beforeEach(async () => { db = await makeDb(); });

describe('category requirements', () => {
  it('only the Master sets them, with sensible limits', async () => {
    const call = (who: string, docs: string, privacy = 'standard') => errorOf(db, who, `select public.set_category_requirements('${ID.cat}', ${docs}, null, null, '${privacy}')`);
    for (const who of [ID.staffA, ID.vendorA, ID.custA]) expect(await call(who, `array['Licence']`)).toMatch(/not allowed/);
    expect(await call(ID.master, `array['Licence', ' Licence ', '']`)).toBeNull();
    expect((await rows<{ required_documents: string[] }>(`select required_documents from categories where id = '${ID.cat}'`))[0]?.required_documents).toEqual(['Licence']);
    expect(await call(ID.master, `array['x']`)).toMatch(/2 to 60/);
    expect(await call(ID.master, `array['a1','a2','a3','a4','a5','a6','a7','a8','a9']`)).toMatch(/8 documents/);
    expect(await call(ID.master, `array['Licence']`, 'secret')).toMatch(/privacy level/);
    expect(await errorOf(db, ID.master, `select public.set_category_requirements('${ID.cat}', null, '${'x'.repeat(501)}', null, 'standard')`)).toMatch(/too long/);
    expect(await errorOf(db, ID.master, `select public.set_category_requirements('${ID.vendorA}', null, null, null, 'standard')`)).toMatch(/category not found/);
  });
  it('everybody can read the requirements and the disclaimer', async () => {
    await require_(`array['Licence']`, `'See a doctor'`, `'พบแพทย์'`);
    for (const who of [ID.custA, ID.vendorA, 'anon']) {
      expect(await as(db, who, `select required_documents, disclaimer_en, disclaimer_th, privacy_level from categories where id = '${ID.cat}'`)).toEqual([{ required_documents: ['Licence'], disclaimer_en: 'See a doctor', disclaimer_th: 'พบแพทย์', privacy_level: 'standard' }]);
    }
  });
});

describe('documents and the verified flag', () => {
  it('stays off without requirements, turns on when every document is approved, and off again when requirements grow', async () => {
    expect(await verified()).toBe(false);
    await require_(`array['Licence', 'Insurance']`);
    expect(await send(ID.vendorA, 'Licence')).toBeNull();
    expect(await send(ID.vendorA, 'Insurance')).toBeNull();
    expect(await verified()).toBe(false);
    expect(await errorOf(db, ID.staffA, `select public.review_vendor_document('${await docId('Licence')}', true, null)`)).toBeNull();
    expect(await verified()).toBe(false);
    expect(await errorOf(db, ID.master, `select public.review_vendor_document('${await docId('Insurance')}', true, null)`)).toBeNull();
    expect(await verified()).toBe(true);
    await require_(`array['Licence', 'Insurance', 'Certificate']`);
    expect(await verified()).toBe(false);
    await require_(`array['Licence']`);
    expect(await verified()).toBe(true);
    await require_(`array[]::text[]`);
    expect(await verified()).toBe(false);
  });
  it('an unapproved provider is not verified even with approved documents', async () => {
    await require_(`array['Licence']`);
    await su(`update categories set required_documents = '{Licence}' where id = '${ID.cat}'`);
    expect(await send(ID.vendorA, 'Licence')).toBeNull();
    await su(`update vendors set approved = false, approval_status = 'rejected' where id = '${ID.vendorA}'`);
    await as(db, ID.staffA, `select public.review_vendor_document('${await docId('Licence')}', true, null)`);
    expect(await verified()).toBe(false);
  });
  it('a rejection needs a reason; the provider reads it, can send a new file, and it goes back to pending', async () => {
    await require_(`array['Licence']`);
    await send(ID.vendorA, 'Licence');
    const id = await docId('Licence');
    expect(await errorOf(db, ID.staffA, `select public.review_vendor_document('${id}', false, '')`)).toMatch(/say why/);
    expect(await errorOf(db, ID.staffA, `select public.review_vendor_document('${id}', false, 'Photo is blurry')`)).toBeNull();
    expect(await as(db, ID.vendorA, `select status, reason from vendor_documents where id = '${id}'`)).toEqual([{ status: 'rejected', reason: 'Photo is blurry' }]);
    expect(await errorOf(db, ID.staffA, `select public.review_vendor_document('${id}', true, null)`)).toMatch(/already reviewed/);
    expect(await send(ID.vendorA, 'Licence', 'licence2.jpg')).toBeNull();
    expect(await as(db, ID.vendorA, `select status, reason, path from vendor_documents where id = '${id}'`)).toEqual([{ status: 'pending', reason: null, path: `${ID.vendorA}/licence2.jpg` }]);
  });
  it('a changed document after approval must be reviewed again, and verified drops', async () => {
    await require_(`array['Licence']`);
    await send(ID.vendorA, 'Licence');
    await as(db, ID.staffA, `select public.review_vendor_document('${await docId('Licence')}', true, null)`);
    expect(await verified()).toBe(true);
    await send(ID.vendorA, 'Licence', 'new.jpg');
    expect(await verified()).toBe(false);
  });
  it('a provider can only send a required document, into their own folder', async () => {
    await require_(`array['Licence']`);
    expect(await send(ID.vendorA, 'Passport')).toMatch(/not required/);
    expect(await errorOf(db, ID.vendorA, `select public.submit_vendor_document('Licence', '${ID.vendorA2}/x.jpg')`)).toMatch(/invalid photo path/);
    expect(await errorOf(db, ID.vendorA, `select public.submit_vendor_document('Licence', '${ID.vendorA}/a/b.jpg')`)).toMatch(/invalid photo path/);
    expect(await errorOf(db, ID.custA, `select public.submit_vendor_document('Licence', '${ID.custA}/x.jpg')`)).toMatch(/only providers/);
    expect(await errorOf(db, 'anon', `select public.submit_vendor_document('Licence', 'x/y.jpg')`)).not.toBeNull();
  });
  it('only staff of that franchise or the Master review; strangers cannot', async () => {
    await require_(`array['Licence']`);
    await send(ID.vendorA, 'Licence');
    const id = await docId('Licence');
    for (const who of [ID.vendorA, ID.custA, ID.vendorB]) expect(await errorOf(db, who, `select public.review_vendor_document('${id}', true, null)`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.staffA, `select public.review_vendor_document('${ID.cat}', true, null)`)).toMatch(/document not found/);
  });
  it('documents are visible to the provider, their franchise staff and the Master only; nobody writes the tables directly', async () => {
    await require_(`array['Licence']`);
    await send(ID.vendorA, 'Licence');
    for (const who of [ID.vendorA, ID.staffA, ID.master]) expect(await as(db, who, 'select id from vendor_documents')).toHaveLength(1);
    for (const who of [ID.vendorA2, ID.custA, ID.vendorB, 'anon']) {
      const err = await errorOf(db, who, 'select id from vendor_documents');
      if (err === null) expect(await as(db, who, 'select id from vendor_documents')).toHaveLength(0);
    }
    for (const who of [ID.vendorA, ID.staffA, ID.master]) {
      expect(await errorOf(db, who, `update vendor_documents set status = 'approved'`)).not.toBeNull();
      expect(await errorOf(db, who, `delete from vendor_documents`)).not.toBeNull();
    }
    expect(await errorOf(db, ID.vendorA, `update vendors set verified = true where id = '${ID.vendorA}'`)).not.toBeNull();
  });
  it('the provider hears about the review', async () => {
    await require_(`array['Licence']`);
    await send(ID.vendorA, 'Licence');
    await as(db, ID.staffA, `select public.review_vendor_document('${await docId('Licence')}', false, 'Photo is blurry')`);
    const n = await rows<{ title: string; body: string }>(`select title, body from notifications where user_id = '${ID.vendorA}' order by created_at desc limit 1`);
    expect(n[0]).toEqual({ title: 'Document rejected', body: 'Licence: Photo is blurry' });
  });
});

describe('private categories and the public page', () => {
  it('hide the address and description of a private category on the public page, and show the verified flag', async () => {
    await su(`update vendors set published = true, description = 'About me', address = '12 Sukhumvit' where id = '${ID.vendorA}'`);
    const page = async () => (await as<{ s: Record<string, unknown> }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as s`))[0]?.s;
    expect(await page()).toMatchObject({ description: 'About me', address: '12 Sukhumvit', verified: false });
    await require_(`array['Licence']`, 'null', 'null', 'private');
    expect(await page()).toMatchObject({ description: null, address: null });
  });
});

describe('private documents storage', () => {
  it('the bucket is private; a provider writes and reads only their own folder, staff of the franchise and the Master read it', async () => {
    expect(await rows(`select public from storage.buckets where id = 'vendor-documents'`)).toEqual([{ public: false }]);
    const put = (who: string, folder: string) => errorOf(db, who, `insert into storage.objects (bucket_id, name, owner) values ('vendor-documents', '${folder}/licence.jpg', '${who}')`);
    expect(await put(ID.vendorA, ID.vendorA)).toBeNull();
    expect({ otherFolder: await put(ID.vendorA, ID.vendorA2) }).not.toEqual({ otherFolder: null });
    expect({ customer: await put(ID.custA, ID.custA) }).not.toEqual({ customer: null });
    expect({ anon: await put('anon', ID.vendorA) }).not.toEqual({ anon: null });
    for (const who of [ID.vendorA, ID.staffA, ID.master]) expect(await as(db, who, `select name from storage.objects where bucket_id = 'vendor-documents'`)).toHaveLength(1);
    for (const who of [ID.vendorA2, ID.custA, ID.vendorB, 'anon']) {
      const err = await errorOf(db, who, `select name from storage.objects where bucket_id = 'vendor-documents'`);
      if (err === null) expect(await as(db, who, `select name from storage.objects where bucket_id = 'vendor-documents'`)).toHaveLength(0);
    }
  });
});
