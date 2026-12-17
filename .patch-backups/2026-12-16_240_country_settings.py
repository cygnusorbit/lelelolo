"""Patch 240: Country settings. A Country holds the basics (currency, language, time zone, phone code, date format, distance unit); offers and orders take the Country's currency (migration 0072)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("240_country_settings")

# ---------- migration ----------
p.create("supabase/migrations/0072_country_settings.sql", r"""-- Country settings: the basics every price, date and label reads. They belong to the Country and are set by the Master (plan: Release 1, Foundation).
-- The columns are added with Thailand's values so the existing Country keeps working, then every default is dropped: a new Country must be given its own values.
alter table countries
  add column time_zone text not null default 'Asia/Bangkok' check (char_length(time_zone) between 3 and 64),
  add column phone_code text not null default '+66' check (phone_code ~ '^\+[0-9]{1,4}$'),
  add column date_format text not null default 'dmy' check (date_format in ('dmy', 'mdy', 'ymd')),
  add column distance_unit text not null default 'km' check (distance_unit in ('km', 'mi'));
alter table countries alter column time_zone drop default, alter column phone_code drop default, alter column date_format drop default,
  alter column distance_unit drop default, alter column currency drop default;

-- The Country a territory belongs to; a territory with none uses the first Country created.
create function app.country_for(p_franchise uuid) returns countries language sql stable security definer set search_path = public as $$
  select c.* from countries c
  where c.id = coalesce((select f.country_id from franchises f where f.id = p_franchise), (select d.id from countries d order by d.created_at, d.id limit 1))
$$;

-- A Country's time zone must exist, and its currency cannot change once a Vendor there has an offer or an order (old prices would be wrong).
create function app.countries_check() returns trigger language plpgsql security definer set search_path = public as $$
begin
  begin
    perform now() at time zone new.time_zone;
  exception when others then
    raise exception 'unknown time zone: %', new.time_zone;
  end;
  if tg_op = 'UPDATE' and new.currency <> old.currency and (
       exists (select 1 from offers o join franchises f on f.id = o.franchise_id where coalesce(f.country_id, (select d.id from countries d order by d.created_at, d.id limit 1)) = new.id)
    or exists (select 1 from orders o join franchises f on f.id = o.franchise_id where coalesce(f.country_id, (select d.id from countries d order by d.created_at, d.id limit 1)) = new.id)
  ) then
    raise exception 'the currency of % cannot change while vendors there have offers or orders', new.code;
  end if;
  return new;
end $$;
create trigger countries_check before insert or update on countries for each row execute function app.countries_check();

-- An offer and an order always carry the currency of their Vendor's Country; whatever the app sends is replaced.
alter table orders add column currency char(3);
update offers set currency = (app.country_for(franchise_id)).currency;
update orders set currency = (app.country_for(franchise_id)).currency;
alter table orders alter column currency set not null;
alter table offers alter column currency drop default;

create function app.set_money_currency() returns trigger language plpgsql security definer set search_path = public as $$
declare cur char(3);
begin
  select c.currency into cur from app.country_for(new.franchise_id) c;
  if cur is null then raise exception 'no country is set up yet: add one under Country settings'; end if;
  new.currency := cur;
  return new;
end $$;
create trigger offers_currency before insert on offers for each row execute function app.set_money_currency();
create trigger orders_currency before insert on orders for each row execute function app.set_money_currency();

-- What the apps and the website read: the basics of the person's Country (a visitor who is not signed in gets the first Country).
-- The time zone is the territory's own when the person has one, because a territory keeps its own time zone.
create function public.my_country_settings() returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object('code', c.code, 'currency', c.currency, 'language', c.default_language,
    'time_zone', coalesce((select f.timezone from franchises f where f.id = app.my_franchise()), c.time_zone),
    'phone_code', c.phone_code, 'date_format', c.date_format, 'distance_unit', c.distance_unit)
  from app.country_for(app.my_franchise()) c
$$;
revoke all on function public.my_country_settings() from public;
grant execute on function public.my_country_settings() to anon, authenticated;
""")

# ---------- test harness and tests ----------
p.replace_once("packages/db-tests/src/harness.ts", "  await db.exec(migration('0071_ranking_tuning.sql'));", "  await db.exec(migration('0071_ranking_tuning.sql'));\n  await db.exec(migration('0072_country_settings.sql'));")

VN = "insert into countries (code, name_en, name_th, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('VN', 'Vietnam', 'เวียดนาม', 'VND', 'en', 'Asia/Ho_Chi_Minh', '+84', 'dmy', 'km')"
p.replace_once("packages/db-tests/src/countries.test.ts", "ID.staffA, `insert into countries (code, name_en, name_th) values ('VN', 'Vietnam', 'เวียดนาม')`", "ID.staffA, `" + VN + "`")
p.replace_once("packages/db-tests/src/countries.test.ts", "insert into countries (code, name_en, name_th, currency, default_language) values ('VN', 'Vietnam', 'เวียดนาม', 'VND', 'en')`", VN + "`")
p.replace_once("packages/db-tests/src/countries.test.ts", "await su(`insert into countries (code, name_en, name_th) values ('VN', 'Vietnam', 'เวียดนาม')`)", "await su(`" + VN + "`)")
p.replace_once("packages/db-tests/src/sponsored.test.ts", "insert into countries (code, name_en, name_th) values ('VN', 'Vietnam', 'เวียดนาม'); ", VN + "; ")

p.create("packages/db-tests/src/countrySettings.test.ts", r"""import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const VN = `insert into countries (code, name_en, name_th, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('VN', 'Vietnam', 'เวียดนาม', 'VND', 'en', 'Asia/Ho_Chi_Minh', '+84', 'dmy', 'km')`;
beforeEach(async () => { db = await makeDb(); });

describe('country settings', () => {
  it('Thailand starts with its basics and a new country must be given its own', async () => {
    const th = (await as<Record<string, string>>(db, 'anon', `select currency, default_language, time_zone, phone_code, date_format, distance_unit from countries where code = 'TH'`))[0]!;
    expect(th).toEqual({ currency: 'THB', default_language: 'th', time_zone: 'Asia/Bangkok', phone_code: '+66', date_format: 'dmy', distance_unit: 'km' });
    expect(await errorOf(db, ID.master, `insert into countries (code, name_en, name_th) values ('LA', 'Laos', 'ลาว')`)).not.toBeNull();
    expect(await errorOf(db, ID.master, VN)).toBeNull();
  });
  it('refuses a time zone that does not exist, a bad phone code and a bad format', async () => {
    const bad = (col: string, val: string) => VN.replace("'VN'", "'XX'").replace(col, val);
    expect(await errorOf(db, ID.master, bad("'Asia/Ho_Chi_Minh'", "'Mars/Olympus'"))).toContain('unknown time zone');
    expect(await errorOf(db, ID.master, bad("'+84'", "'84'"))).not.toBeNull();
    expect(await errorOf(db, ID.master, bad("'dmy'", "'xyz'"))).not.toBeNull();
    expect(await errorOf(db, ID.master, bad("'km'", "'furlong'"))).not.toBeNull();
  });
  it('the currency cannot change once vendors there have offers, but a country with none can change', async () => {
    expect(await errorOf(db, ID.master, `update countries set currency = 'USD' where code = 'TH'`)).toContain('cannot change');
    await su(VN);
    expect(await errorOf(db, ID.master, `update countries set currency = 'USD' where code = 'VN'`)).toBeNull();
    expect(await errorOf(db, ID.master, `update countries set time_zone = 'Asia/Tokyo' where code = 'VN'`)).toBeNull();
    expect(await errorOf(db, ID.master, `update countries set time_zone = 'Nowhere/Land' where code = 'VN'`)).toContain('unknown time zone');
  });
  it('offers and orders take the currency of their vendor country, whatever the app sends', async () => {
    await su(`${VN}; update franchises set country_id = (select id from countries where code = 'VN') where id = '${ID.fB}'`);
    await su(`insert into offers (franchise_id, vendor_id, category_id, title, price_minor, currency) values ('${ID.fB}', '${ID.vendorB}', '${ID.cat}', 'Fix a tap', 500, 'THB')`);
    await su(`insert into offers (franchise_id, vendor_id, category_id, title, price_minor) values ('${ID.fA}', '${ID.vendorA}', '${ID.cat}', 'Paint a wall', 900)`);
    const cur = async (title: string) => (await db.query<{ currency: string }>(`select currency from offers where title = '${title}'`)).rows[0]!.currency;
    expect(await cur('Fix a tap')).toBe('VND');
    expect(await cur('Paint a wall')).toBe('THB');
    expect((await db.query<{ currency: string }>(`select currency from orders where id = '${ID.orderA}'`)).rows[0]!.currency).toBe('THB');
  });
  it('the apps read the basics of their own country, and a visitor gets the first country', async () => {
    const mine = (await as<{ s: Record<string, string> }>(db, ID.custA, 'select public.my_country_settings() as s'))[0]!.s;
    expect(mine).toEqual({ code: 'TH', currency: 'THB', language: 'th', time_zone: 'Asia/Bangkok', phone_code: '+66', date_format: 'dmy', distance_unit: 'km' });
    const visitor = (await as<{ s: Record<string, string> }>(db, 'anon', 'select public.my_country_settings() as s'))[0]!.s;
    expect(visitor.code).toBe('TH');
    await su(`${VN}; update franchises set country_id = (select id from countries where code = 'VN') where id = '${ID.fB}'`);
    const vn = (await as<{ s: Record<string, string> }>(db, ID.custB, 'select public.my_country_settings() as s'))[0]!.s;
    expect(vn.code).toBe('VN');
    expect(vn.currency).toBe('VND');
    expect(vn.phone_code).toBe('+84');
  });
});
""")

# ---------- website page ----------
W = "apps/web/src/app/admin/countries/page.tsx"
p.replace_once(W, "type Country = { id: string; code: string; name_en: string; name_th: string; currency: string; default_language: 'en' | 'th' };",
 "type Country = { id: string; code: string; name_en: string; name_th: string; currency: string; default_language: 'en' | 'th'; time_zone: string; phone_code: string; date_format: 'dmy' | 'mdy' | 'ymd'; distance_unit: 'km' | 'mi' };")
p.replace_once(W, "const LANGUAGES = [{ value: 'en', label: 'English' }, { value: 'th', label: 'Thai' }];",
 r"""const LANGUAGES = [{ value: 'en', label: 'English' }, { value: 'th', label: 'Thai' }];
const DATE_FORMATS = [{ value: 'dmy', label: 'Day / month / year (31/12/2026)' }, { value: 'mdy', label: 'Month / day / year (12/31/2026)' }, { value: 'ymd', label: 'Year / month / day (2026/12/31)' }];
const DISTANCE_UNITS = [{ value: 'km', label: 'Kilometres' }, { value: 'mi', label: 'Miles' }];
/** The browser's own lists of time zones and currencies; older browsers without them get a short list. */
const browserList = (kind: 'timeZone' | 'currency', fallback: string[]): string[] => {
  const fn = (Intl as unknown as { supportedValuesOf?: (k: string) => string[] }).supportedValuesOf;
  return fn ? fn(kind) : fallback;
};
const TIME_ZONES = Array.from(new Set(['UTC', ...browserList('timeZone', ['Asia/Bangkok'])]));
const CURRENCIES = browserList('currency', ['THB', 'USD', 'EUR', 'JPY', 'VND', 'IDR', 'MYR', 'SGD', 'PHP', 'CNY', 'INR', 'GBP', 'AUD']);
const choose = (all: string[], current: string) => [{ value: '', label: 'Choose' }, ...(current !== '' && !all.includes(current) ? [current, ...all] : all).map((v) => ({ value: v, label: v }))];
const PHONE_CODE = /^\+[0-9]{1,4}$/;
const BLANK = { code: '', nameEn: '', nameTh: '', currency: '', language: 'en', timeZone: '', phoneCode: '', dateFormat: 'dmy', distanceUnit: 'km' };
type Basics = { currency: string; language: string; timeZone: string; phoneCode: string; dateFormat: string; distanceUnit: string };""")
p.replace_once(W, "/** Master: the countries, each territory's country, and each country's colour theme. Currency and default language are stored for later; prices and the apps' language do not follow them yet. */",
 "/** Master: the countries and their basics (currency, language, time zone, phone code, date format, distance unit), each territory's country, and each country's colour theme. The apps do not read the basics yet. */")
p.replace_once(W, "client.from('countries').select('id, code, name_en, name_th, currency, default_language').order('name_en')",
 "client.from('countries').select('id, code, name_en, name_th, currency, default_language, time_zone, phone_code, date_format, distance_unit').order('name_en')")
p.replace_once(W, "const [draft, setDraft] = useState({ code: '', nameEn: '', nameTh: '', currency: 'THB', language: 'en' });",
 "const [draft, setDraft] = useState(BLANK);\n  const [editFor, setEditFor] = useState('');\n  const [edit, setEdit] = useState<Basics | null>(null);")
p.replace_once(W, "const valid = /^[A-Za-z]{2}$/.test(draft.code) && draft.nameEn.trim() !== '' && draft.nameTh.trim() !== '' && /^[A-Za-z]{3}$/.test(draft.currency);",
 """const valid = /^[A-Za-z]{2}$/.test(draft.code) && draft.nameEn.trim() !== '' && draft.nameTh.trim() !== '' && draft.currency !== '' && draft.timeZone !== '' && PHONE_CODE.test(draft.phoneCode.trim());
  const pick = (id: string) => {
    setEditFor(id);
    const c = list.find((x) => x.id === id);
    setEdit(c ? { currency: c.currency, language: c.default_language, timeZone: c.time_zone, phoneCode: c.phone_code, dateFormat: c.date_format, distanceUnit: c.distance_unit } : null);
  };
  const saveBasics = async () => {
    if (!client || !edit || editFor === '' || !PHONE_CODE.test(edit.phoneCode.trim())) return;
    await run(async () => client.from('countries').update({ currency: edit.currency.toUpperCase(), default_language: edit.language, time_zone: edit.timeZone, phone_code: edit.phoneCode.trim(), date_format: edit.dateFormat, distance_unit: edit.distanceUnit }).eq('id', editFor), 'Country saved', refresh);
  };""")
p.replace_once(W, "currency: draft.currency.toUpperCase(), default_language: draft.language }), 'Country added', refresh);",
 "currency: draft.currency.toUpperCase(), default_language: draft.language, time_zone: draft.timeZone, phone_code: draft.phoneCode.trim(), date_format: draft.dateFormat, distance_unit: draft.distanceUnit }), 'Country added', refresh);")
p.replace_once(W, "if (ok) setDraft({ code: '', nameEn: '', nameTh: '', currency: 'THB', language: 'en' });", "if (ok) setDraft(BLANK);")
p.replace_once(W, '<Shell area="master" title="Countries">\n      <Card title="Countries">', '<Shell area="master" title="Country settings">\n      <Card title="Country settings">')
p.replace_once(W, "Currency and default language are stored for later: prices still use baht and the apps still follow the phone's language.</Muted>",
 "A country also holds the basics that prices, dates and labels will read: currency, default language, time zone, phone code, date format and distance unit. The apps do not read the basics yet, so prices still show baht until the next step. A country's currency cannot change once a vendor there has an offer or an order.</Muted>")
p.replace_once(W, "head={['Code', 'Name (English / Thai)', 'Currency', 'Default language', '']}", "head={['Code', 'Name (English / Thai)', 'Currency', 'Default language', 'Time zone', 'Phone code', 'Date format', 'Distance unit', '']}")
p.replace_once(W, "c.currency, c.default_language === 'th' ? 'Thai' : 'English', <Button", "c.currency, c.default_language === 'th' ? 'Thai' : 'English', c.time_zone, c.phone_code, c.date_format, c.distance_unit === 'mi' ? 'Miles' : 'Kilometres', <Button")
p.replace_once(W, '<Field label="Currency (3 letters)" value={draft.currency} onChange={(v) => setDraft({ ...draft, currency: v })} maxLength={3} />',
 '<Select label="Currency" value={draft.currency} onChange={(v) => setDraft({ ...draft, currency: v })} options={choose(CURRENCIES, draft.currency)} />')
p.replace_once(W, "<Select label=\"Default language\" value={draft.language} onChange={(v) => setDraft({ ...draft, language: v })} options={LANGUAGES} />",
 """<Select label="Default language" value={draft.language} onChange={(v) => setDraft({ ...draft, language: v })} options={LANGUAGES} />
          <Select label="Time zone" value={draft.timeZone} onChange={(v) => setDraft({ ...draft, timeZone: v })} options={choose(TIME_ZONES, draft.timeZone)} />
          <Field label="Phone code (for example +66)" value={draft.phoneCode} onChange={(v) => setDraft({ ...draft, phoneCode: v })} inputMode="tel" maxLength={5} />
          <Select label="Date format" value={draft.dateFormat} onChange={(v) => setDraft({ ...draft, dateFormat: v })} options={DATE_FORMATS} />
          <Select label="Distance unit" value={draft.distanceUnit} onChange={(v) => setDraft({ ...draft, distanceUnit: v })} options={DISTANCE_UNITS} />""")
p.replace_once(W, '      <Card title="Territories">', """      {list.length > 0 ? (
        <Card title="Change a country's basics">
          <Muted>Pick a country, change its basics, then save. The currency is locked while a vendor in that country has an offer or an order.</Muted>
          <Select label="Country" value={editFor} onChange={pick} options={[{ value: '', label: 'Choose' }, ...list.map((c) => ({ value: c.id, label: c.name_en }))]} />
          {edit ? (
            <>
              <Row>
                <Select label="Currency" value={edit.currency} onChange={(v) => setEdit({ ...edit, currency: v })} options={choose(CURRENCIES, edit.currency)} />
                <Select label="Default language" value={edit.language} onChange={(v) => setEdit({ ...edit, language: v })} options={LANGUAGES} />
                <Select label="Time zone" value={edit.timeZone} onChange={(v) => setEdit({ ...edit, timeZone: v })} options={choose(TIME_ZONES, edit.timeZone)} />
              </Row>
              <Row>
                <Field label="Phone code (for example +66)" value={edit.phoneCode} onChange={(v) => setEdit({ ...edit, phoneCode: v })} inputMode="tel" maxLength={5} />
                <Select label="Date format" value={edit.dateFormat} onChange={(v) => setEdit({ ...edit, dateFormat: v })} options={DATE_FORMATS} />
                <Select label="Distance unit" value={edit.distanceUnit} onChange={(v) => setEdit({ ...edit, distanceUnit: v })} options={DISTANCE_UNITS} />
              </Row>
              <Row><Button label="Save basics" onClick={() => { void saveBasics(); }} disabled={busy || !PHONE_CODE.test(edit.phoneCode.trim())} /></Row>
            </>
          ) : null}
        </Card>
      ) : null}

      <Card title="Territories">""")
p.replace_once("apps/web/src/lib/nav.ts", "{ href: '/admin/countries', label: 'Countries',", "{ href: '/admin/countries', label: 'Country settings',")

# ---------- docs ----------
PLAN = "docs/MASTER_PLAN.md"
p.replace_once(PLAN, "**Country**, **Countries** (Master page), **Country theme**", "**Country**, **Country settings** (Master page, called Countries before 2026-12-16), **Country theme**")
p.replace_once(PLAN, "Website, Admin, Countries: the Master adds countries (code, names, currency, default language)", "Website, Admin, Country settings: the Master adds countries (code, names, currency, default language, time zone, phone code, date format, distance unit)")
p.replace_once(PLAN, "A territory uses its Country's values; only the time zone can be overridden per territory.", "A territory uses its Country's values, except the time zone, which each territory keeps on its own record.")
p.replace_once(PLAN, "(proposed 2026-12-16, waiting for the user's OK)", "(approved 2026-12-16: the user answered go; Normal price and Discount price are to be confirmed when the price form is built)")
p.replace_once(PLAN, "Until the user answers, no screen uses them.", "Only Normal price and Discount price are not used by any screen yet.")
p.replace_once("docs/STATUS.md", "## Current position\n",
 "## Current position\n- Country settings (patch 240, migration 0072, NOT yet applied to TEST): a Country holds currency, default language, time zone, phone code, date format and distance unit (Master page Country settings, was Countries); a new Country must be given every value (no defaults); a Country's currency is locked once a vendor there has an offer or an order; offers and orders always take their Vendor's Country currency (orders.currency is new); public.my_country_settings() gives the apps the basics. The apps do not read it yet: next step is one money and time helper, then the smart form fields.\n")
p.replace_once("docs/TEST_CHECKLIST.md", "\n87. [ ] ", "\n88. [ ] Website, Admin, Country settings (migration 0072 on TEST first): Thailand shows THB, Thai, Asia/Bangkok, +66, day/month/year, Kilometres. Add a country: Currency, Time zone and Phone code must be chosen or typed before Add country works. Change a country's basics: pick Thailand and try another Currency; it is refused while vendors have offers. A wrong phone code such as 84 keeps Save basics off.\n87. [ ] ")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n",
 "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Country settings (migration 0072): each Country holds currency, language, time zone, phone code, date format and distance unit; offers and orders take their Vendor's Country currency\n")
p.apply()
