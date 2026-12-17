import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const place = (who: string, kind: string, label: string, id = 'null') =>
  as<{ id: string }>(db, who, `select public.save_place(${id}, '${kind}', '${label}', '1 Sukhumvit', 'Gate 2', 13.75, 100.5) as id`);
const contact = (who: string, name: string, phone: string) => as<{ id: string }>(db, who, `select public.save_emergency_contact(null, '${name}', '${phone}') as id`);
const settings = (police = "'191'", places = 20, contacts = 5) => `select public.set_account_settings(${police}, '1669', '+66 2 000 0000', 'Help@Example.com', ${places}, ${contacts})`;
const promo = (who: string, franchise = 'null', action = "'rewards'", category = 'null', ends = 'null') =>
  as<{ id: string }>(db, who, `select public.save_promo(null, ${franchise}, 'Hello', 'สวัสดี', 'Body', 'ข้อความ', ${action}, ${category}, null, ${ends}, 0, true) as id`);

describe('profile edit', () => {
  it('a person edits their own name, email and preferred payment; bad emails and long names are refused', async () => {
    expect(await errorOf(db, ID.custA, `select public.update_my_profile('  Somchai  ', ' Somchai@Example.com ', 'promptpay')`)).toBeNull();
    expect((await as(db, ID.custA, `select display_name, email, preferred_payment from profiles where id = '${ID.custA}'`)))
      .toEqual([{ display_name: 'Somchai', email: 'somchai@example.com', preferred_payment: 'promptpay' }]);
    expect(await errorOf(db, ID.custA, `select public.update_my_profile('A', 'not-an-email', null)`)).toContain('email address looks wrong');
    expect(await errorOf(db, ID.custA, `select public.update_my_profile(repeat('a', 61), null, null)`)).toContain('name is too long');
    expect(await errorOf(db, ID.custA, `select public.update_my_profile('', '', null)`)).toBeNull();
    expect((await as(db, ID.custA, `select display_name, email from profiles where id = '${ID.custA}'`))).toEqual([{ display_name: null, email: null }]);
  });
  it('the profile can no longer be written directly (the phone number stays what sign-in proved)', async () => {
    expect(await errorOf(db, ID.custA, `update profiles set phone = '+669999' where id = '${ID.custA}'`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `update profiles set display_name = 'X' where id = '${ID.custA}'`)).not.toBeNull();
  });
});

describe('saved places', () => {
  it('owner only: others and guests cannot see them; one Home and one Work each; edits and deletes only by the owner', async () => {
    const [home] = await place(ID.custA, 'home', 'Home');
    await place(ID.custA, 'work', 'Office');
    await place(ID.custA, 'other', 'Gym');
    expect(await errorOf(db, ID.custA, `select public.save_place(null, 'home', 'Second home', '', '', 13.7, 100.5)`)).toContain('already have a home');
    expect(await as(db, ID.custA, 'select label from saved_places order by label')).toEqual([{ label: 'Gym' }, { label: 'Home' }, { label: 'Office' }]);
    expect(await as(db, ID.custA2, 'select id from saved_places')).toEqual([]);
    expect(await as(db, ID.master, 'select id from saved_places')).toEqual([]);
    expect(await errorOf(db, ID.custA2, `select public.save_place('${home!.id}', 'home', 'Mine now', '', '', 13.7, 100.5)`)).toContain('place not found');
    expect(await errorOf(db, ID.custA2, `select public.delete_place('${home!.id}')`)).toContain('place not found');
    expect(await errorOf(db, ID.custA, `select public.save_place('${home!.id}', 'home', 'Condo', '', '', 13.8, 100.6)`)).toBeNull();
    expect(await errorOf(db, ID.custA, `insert into saved_places (user_id, kind, label, lat, lng) values ('${ID.custA}', 'other', 'x', 1, 1)`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `select public.delete_place('${home!.id}')`)).toBeNull();
    expect(await as(db, ID.custA, 'select count(*)::int as n from saved_places')).toEqual([{ n: 2 }]);
  });
  it('checks the name and location, and stops at the limit the Master sets', async () => {
    expect(await errorOf(db, ID.custA, `select public.save_place(null, 'other', '  ', '', '', 13.7, 100.5)`)).toContain('give the place a name');
    expect(await errorOf(db, ID.custA, `select public.save_place(null, 'other', 'X', '', '', 95, 100.5)`)).toContain('location is missing');
    expect(await errorOf(db, ID.custA, `select public.save_place(null, 'shop', 'X', '', '', 13, 100)`)).toContain('unknown place type');
    await as(db, ID.master, settings("'191'", 2));
    await place(ID.custA, 'other', 'One');
    await place(ID.custA, 'other', 'Two');
    expect(await errorOf(db, ID.custA, `select public.save_place(null, 'other', 'Three', '', '', 13.7, 100.5)`)).toContain('limit reached');
  });
});

describe('emergency contacts and account settings', () => {
  it('owner only; phone numbers are tidied and checked; the limit is a setting', async () => {
    const [c] = await contact(ID.custA, 'Mum', '+66 81-234 5678');
    expect(await as(db, ID.custA, 'select name, phone from emergency_contacts')).toEqual([{ name: 'Mum', phone: '+66812345678' }]);
    expect(await as(db, ID.custA2, 'select id from emergency_contacts')).toEqual([]);
    expect(await errorOf(db, ID.custA, `select public.save_emergency_contact(null, 'Dad', 'call me')`)).toContain('phone number looks wrong');
    expect(await errorOf(db, ID.custA2, `select public.delete_emergency_contact('${c!.id}')`)).toContain('contact not found');
    await as(db, ID.master, settings("'191'", 20, 1));
    expect(await errorOf(db, ID.custA, `select public.save_emergency_contact(null, 'Dad', '0812345678')`)).toContain('limit reached');
  });
  it('only the Master changes account settings; everyone (guests too) can read the emergency numbers', async () => {
    expect(await errorOf(db, ID.staffA, settings())).toContain('not allowed');
    expect(await errorOf(db, ID.master, settings("'police'"))).toContain('3 to 6 digits');
    expect(await errorOf(db, ID.master, settings("'191'", 0))).toContain('limit out of range');
    expect(await errorOf(db, ID.master, settings("'911'"))).toBeNull();
    expect(await as(db, 'anon', 'select police_number, ambulance_number, support_email from account_settings'))
      .toEqual([{ police_number: '911', ambulance_number: '1669', support_email: 'help@example.com' }]);
    expect(await as(db, 'anon', 'select support_phone from account_settings')).toEqual([{ support_phone: '+6620000000' }]);
  });
});

describe('SOS', () => {
  it('records an alert for the franchise team and the Master, tells them, and does not repeat within 10 minutes', async () => {
    const [a] = await as<{ id: string }>(db, ID.custA, `select public.raise_sos('${ID.orderA}', 13.75, 100.5) as id`);
    const [b] = await as<{ id: string }>(db, ID.custA, `select public.raise_sos(null, 13.76, 100.5) as id`);
    expect(b!.id).toBe(a!.id);
    expect(await as(db, ID.staffA, 'select status, lat from sos_alerts')).toEqual([{ status: 'open', lat: 13.76 }]);
    expect(await as(db, ID.vendorB, 'select id from sos_alerts')).toEqual([]);
    expect(await as(db, ID.custA2, 'select id from sos_alerts')).toEqual([]);
    expect(await as(db, ID.staffA, `select kind from notifications`)).toEqual([{ kind: 'alerts' }]);
    expect(await as(db, ID.master, `select count(*)::int as n from notifications where kind = 'alerts'`)).toEqual([{ n: 1 }]);
    expect(await errorOf(db, ID.custA, `select public.close_sos('${a!.id}', 'ok')`)).toContain('not allowed');
    expect(await errorOf(db, ID.staffA, `select public.close_sos('${a!.id}', 'Called the customer, all fine')`)).toBeNull();
    expect(await errorOf(db, ID.staffA, `select public.close_sos('${a!.id}', null)`)).toContain('already closed');
  });
  it('an order that is not the caller\'s is refused', async () => {
    expect(await errorOf(db, ID.custA2, `select public.raise_sos('${ID.orderA}', null, null)`)).toContain('order not found');
  });
});

describe('home promos', () => {
  it('the Master makes promos for everyone; staff only for their franchise; people see everyone\'s plus their own franchise\'s', async () => {
    expect(await errorOf(db, ID.staffA, `select public.save_promo(null, null, 'a', 'a', '', '', 'rewards', null, null, null, 0, true)`)).toContain('not allowed');
    await promo(ID.master);
    await promo(ID.staffA, `'${ID.fA}'`, "'category'", `'${ID.cat}'`);
    expect(await errorOf(db, ID.staffA, `select public.save_promo(null, '${ID.fB}', 'a', 'a', '', '', 'rewards', null, null, null, 0, true)`)).toContain('not allowed');
    expect(await errorOf(db, ID.master, `select public.save_promo(null, null, 'a', 'a', '', '', 'category', null, null, null, 0, true)`)).toContain('choose the category');
    expect(await as(db, ID.custA, 'select count(*)::int as n from public.my_home_promos()')).toEqual([{ n: 2 }]);
    expect(await as(db, ID.custB, 'select count(*)::int as n from public.my_home_promos()')).toEqual([{ n: 1 }]);
    expect(await as(db, 'anon', 'select count(*)::int as n from public.my_home_promos()')).toEqual([{ n: 1 }]);
  });
  it('ended or switched-off promos are hidden from people; only an editor deletes', async () => {
    const [p] = await promo(ID.master);
    await db.exec(`update home_promos set starts_at = now() - interval '2 days', ends_at = now() - interval '1 day'`);
    expect(await as(db, ID.custA, 'select id from home_promos')).toEqual([]);
    expect(await errorOf(db, ID.staffA, `select public.delete_promo('${p!.id}')`)).toContain('not allowed');
    expect(await errorOf(db, ID.master, `select public.delete_promo('${p!.id}')`)).toBeNull();
  });
});

describe('home widgets and log out everywhere', () => {
  it('the customer list knows the wallet and promos widgets, the wallet first', async () => {
    const rows = await as<{ widget_key: string }>(db, ID.custA, `select widget_key from public.get_home_widgets('customer')`);
    expect(rows.map((r) => r.widget_key)).toEqual(['wallet', 'services', 'promos', 'offer_cards', 'notification_prompt', 'request_now', 'promo_invite', 'nearby', 'map_preview', 'coins', 'recent_orders']);
  });
  it('removes every push token of the caller and nobody else\'s', async () => {
    await as(db, ID.custA, `select public.register_push_token('ExponentPushToken[a1]', 'ios', 'customer', 'en')`);
    await as(db, ID.custA, `select public.register_push_token('ExponentPushToken[a2]', 'android', 'customer', 'en')`);
    await as(db, ID.custA2, `select public.register_push_token('ExponentPushToken[b1]', 'ios', 'customer', 'en')`);
    expect(await as(db, ID.custA, 'select public.remove_all_my_push_tokens() as n')).toEqual([{ n: 2 }]);
    expect((await db.query('select token from device_push_tokens')).rows).toEqual([{ token: 'ExponentPushToken[b1]' }]);
  });
  it('the data export includes saved places and emergency contacts', async () => {
    await place(ID.custA, 'home', 'Home');
    await contact(ID.custA, 'Mum', '0812345678');
    const [r] = await as<{ d: { saved_places: { label: string }[]; emergency_contacts: { name: string }[] } }>(db, ID.custA, 'select public.export_my_data() as d');
    expect(r!.d.saved_places.map((p) => p.label)).toEqual(['Home']);
    expect(r!.d.emergency_contacts.map((c) => c.name)).toEqual(['Mum']);
  });
});
