"""Patch 234: Sponsored vendors by Country (migration 0069)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("234_sponsored_country")
p.replace_once("packages/db-tests/src/harness.ts", "  await db.exec(migration('0068_country_language.sql'));", "  await db.exec(migration('0068_country_language.sql'));\n  await db.exec(migration('0069_sponsored_country.sql'));")
p.replace_once("packages/db-tests/src/sponsored.test.ts", "  it('removing works, is logged and customers cannot read the list', async () => {", """  it('a Country entry shows only to customers in that Country', async () => {
    const th = (await db.query<{ id: string }>(`select id from countries where code = 'TH'`)).rows[0]!.id;
    await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false); insert into countries (code, name_en, name_th) values ('VN', 'Vietnam', 'เวียดนาม'); update franchises set country_id = '${th}' where id = '${ID.fA}'`);
    const vn = (await db.query<{ id: string }>(`select id from countries where code = 'VN'`)).rows[0]!.id;
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', null, null, '${vn}')`)).toBeNull();
    expect((await ranks()).some((x) => x.sponsored)).toBe(false); // custA is in Thailand
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', null, null, '${th}')`)).toBeNull();
    expect((await ranks()).some((x) => x.sponsored)).toBe(true);
    expect((await as<{ country_name: string }>(db, ID.master, `select country_name from public.sponsored_list()`))[0]!.country_name).toBe('Thailand');
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', null, null, null)`)).toBeNull();
    expect((await ranks()).some((x) => x.sponsored)).toBe(true); // everywhere
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', null, null, gen_random_uuid())`)).toContain('country not found');
  });
  it('removing works, is logged and customers cannot read the list', async () => {""")
R = "apps/web/src/app/admin/ranking/page.tsx"
p.replace_once(R, "type Sponsor = { vendor_id: string; shop_name: string; starts_at: string; ends_at: string | null; live: boolean };", "type Sponsor = { vendor_id: string; shop_name: string; starts_at: string; ends_at: string | null; live: boolean; country_name: string | null };")
p.replace_once(R, "  const sponsored = useLoad<Sponsor[]>(", "  const countries = useLoad<{ id: string; name: string }[]>(async () => (client ? client.from('countries').select('id, name:name_en').order('name_en') : { data: null, error: { message: 'not connected' } }));\n  const [sponsorCountry, setSponsorCountry] = useState('');\n  const sponsored = useLoad<Sponsor[]>(")
p.replace_once(R, "p_ends: toIso(sponsorEnd) }), 'Vendor sponsored', async () => { setSponsorVendor('');", "p_ends: toIso(sponsorEnd), p_country: sponsorCountry === '' ? null : sponsorCountry }), 'Vendor sponsored', async () => { setSponsorVendor(''); setSponsorCountry('');")
p.replace_once(R, "head={['Vendor', 'From', 'Until', 'Live now', '']}", "head={['Vendor', 'Country', 'From', 'Until', 'Live now', '']}")
p.replace_once(R, "rows={(sponsored.data ?? []).map((s) => [s.shop_name, day(s.starts_at),", "rows={(sponsored.data ?? []).map((s) => [s.shop_name, s.country_name ?? 'Everywhere', day(s.starts_at),")
p.replace_once(R, "          <Field label=\"First day\" value={sponsorStart}", "          <Select label=\"Country\" value={sponsorCountry} onChange={setSponsorCountry} options={[{ value: '', label: 'Everywhere' }, ...(countries.data ?? []).map((c) => ({ value: c.id, label: c.name }))]} />\n          <Field label=\"First day\" value={sponsorStart}")
p.replace_once("docs/MASTER_PLAN.md", "A promo for everyone can be aimed at one country", "A Sponsored vendor can be limited to one country (Ranking, Sponsored vendors). A promo for everyone can be aimed at one country")
p.replace_once("docs/STATUS.md", "- Country default language (patch 232,", "- Sponsored by Country (patch 234, migration 0069, applied to TEST): the Master can limit a Sponsored vendor to one Country on Admin, Ranking; no Country means everywhere. Customers see the Sponsored label only for entries for everyone or for their territory's Country. Not verified in a browser or on a phone.\n- Country default language (patch 232,")
p.replace_once("docs/TEST_CHECKLIST.md", "83. [ ] Country default language:", "84. [ ] Website, Admin, Ranking, Sponsored vendors: sponsor a vendor for one Country: customers of that Country's territories see the Sponsored label, customers elsewhere do not. Choose Everywhere: everyone sees it.\n83. [ ] Country default language:")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Sponsored vendors by Country (migration 0069): the Master can limit a Sponsored vendor to one Country\n")
p.apply()
