"""Patch 228: Sponsored vendors (migration 0066): Recommended sort, Sponsored label, Master section on the Ranking page."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("228_sponsored")
S = "packages/discovery/src/search.ts"
p.replace_once(S, "  topRated?: boolean;\n};", "  topRated?: boolean;\n  /** The Master put this vendor in a Sponsored spot for now (migration 0066): labelled Sponsored and ranked with the boosted vendors. */\n  sponsored?: boolean;\n};")
p.replace_once(S, "Number((b.boostPercent ?? 0) > 0) - Number((a.boostPercent ?? 0) > 0) ||", "Number(paid(b)) - Number(paid(a)) ||")
p.replace_once(S, "    const value = (v: SearchResult): number =>", "    const paid = (v: SearchResult): boolean => v.sponsored === true || (v.boostPercent ?? 0) > 0;\n    const value = (v: SearchResult): number =>")
R = "packages/discovery/src/rows.ts"
p.replace_once(R, "top_rated: z.boolean().optional() });", "top_rated: z.boolean().optional(), sponsored: z.boolean().optional() });")
p.replace_once(R, "topRated: rank.get(v.id)?.top_rated === true,\n", "topRated: rank.get(v.id)?.top_rated === true, sponsored: rank.get(v.id)?.sponsored === true,\n")
p.replace_once("packages/i18n/src/messages/en.ts", "  'v.topRated': ' · Top rated',", "  'v.topRated': ' · Top rated',\n  'v.sponsored': 'Sponsored',")
p.replace_once("packages/i18n/src/messages/th.ts", "  'v.topRated': ' · คะแนนสูงสุด',", "  'v.topRated': ' · คะแนนสูงสุด',\n  'v.sponsored': 'ได้รับการสนับสนุน',")
W = "apps/customer/src/home/CustomerWidgets.tsx"
p.replace_once(W, "      <TranslatedText numberOfLines={2} style={{ ...nativeText.h3 }} text={vendor.name} />\n      <Text numberOfLines={1} style={{ ...nativeText.body }}>{rating === null", "      {vendor.sponsored ? <Text style={{ ...nativeText.label, color: colors.textMuted }}>{t('v.sponsored')}</Text> : null}\n      <TranslatedText numberOfLines={2} style={{ ...nativeText.h3 }} text={vendor.name} />\n      <Text numberOfLines={1} style={{ ...nativeText.body }}>{rating === null")
V = "apps/customer/src/components/VendorCard.tsx"
p.replace_once(V, "          {tag ? <Text style={{ ...nativeText.label, color: colors.primaryInk }}>{tag}</Text> : null}", "          {tag ? <Text style={{ ...nativeText.label, color: colors.primaryInk }}>{tag}</Text> : null}\n          {vendor.sponsored ? <Text style={{ ...nativeText.label, color: colors.textMuted }}>{translate('v.sponsored')}</Text> : null}")
W2 = "apps/web/src/app/admin/ranking/page.tsx"
p.replace_once(W2, "type Entry = {", "type Sponsor = { vendor_id: string; shop_name: string; starts_at: string; ends_at: string | null; live: boolean };\ntype Entry = {")
p.replace_once(W2, "  const log = useLoad<Entry[]>(", "  const sponsored = useLoad<Sponsor[]>(async () => (client ? client.rpc('sponsored_list') : { data: null, error: { message: 'not connected' } }));\n  const [sponsorVendor, setSponsorVendor] = useState('');\n  const [sponsorStart, setSponsorStart] = useState('');\n  const [sponsorEnd, setSponsorEnd] = useState('');\n  const [maxSponsored, setMaxSponsored] = useState('');\n  const log = useLoad<Entry[]>(")
p.replace_once(W2, "completed_cap, max_pins, weight_reply, half_life_days, badge_top_n, badge_min_reviews').single()", "completed_cap, max_pins, weight_reply, half_life_days, badge_top_n, badge_min_reviews, max_sponsored').single()")
p.replace_once(W2, "badge_min_reviews: number };", "badge_min_reviews: number; max_sponsored: number };")
p.replace_once(W2, "    if (s) setV({", "    if (s) setMaxSponsored(String(s.max_sponsored));\n    if (s) setV({")
p.replace_once(W2, "await Promise.all([settings.reload(), preview.reload(), log.reload(), board.reload()]);", "await Promise.all([settings.reload(), preview.reload(), log.reload(), board.reload(), sponsored.reload()]);")
p.replace_once(W2, "  const pin = (id: string, pinned: boolean) =>", """  const isDay = (x: string) => x === '' || /^\\d{4}-\\d{2}-\\d{2}$/.test(x);
  const toIso = (x: string): string | null => (x === '' ? null : new Date(`${x}T00:00:00`).toISOString());
  const sponsor = () => {
    if (!client || sponsorVendor === '') return;
    if (!isDay(sponsorStart) || !isDay(sponsorEnd)) { return; }
    void run(async () => client.rpc('set_sponsored', { p_vendor: sponsorVendor, p_starts: toIso(sponsorStart), p_ends: toIso(sponsorEnd) }), 'Vendor sponsored', async () => { setSponsorVendor(''); setSponsorStart(''); setSponsorEnd(''); await refresh(); });
  };
  const unsponsor = (id: string) => { if (client) void run(async () => client.rpc('remove_sponsored', { p_vendor: id }), 'Sponsored removed', refresh); };
  const saveMaxSponsored = () => { if (client) void run(async () => client.rpc('set_max_sponsored', { p_max: Number(maxSponsored) }), 'Limit saved', refresh); };
  const day = (iso: string | null) => (iso ? iso.slice(0, 10) : 'no end');
  const pin = (id: string, pinned: boolean) =>""")
p.replace_once(W2, "      <Card title=\"Leaderboard\">", """      <Card title="Sponsored vendors">
        <Muted>Vendors you choose appear in the Sponsored spots on the customer front page for the dates you set, always labelled "Sponsored". They rank just below Pinned vendors. This is set by hand; nothing is charged. Dates look like 2026-12-31; leave the first day empty to start now and the last day empty for no end.</Muted>
        {sponsored.error ? <Notice kind="error">{sponsored.error}</Notice> : null}
        <Table head={['Vendor', 'From', 'Until', 'Live now', '']} empty="No sponsored vendors yet." loading={sponsored.loading}
          rows={(sponsored.data ?? []).map((s) => [s.shop_name, day(s.starts_at), day(s.ends_at), s.live ? 'Yes' : 'No', <Button key={s.vendor_id} label="Remove" variant="secondary" onClick={() => unsponsor(s.vendor_id)} disabled={busy} />])} />
        <Row>
          <Select label="Vendor" value={sponsorVendor} onChange={setSponsorVendor} options={[{ value: '', label: 'Choose a vendor' }, ...(preview.data ?? []).map((r) => ({ value: r.vendor_id, label: r.shop_name }))]} />
          <Field label="First day" value={sponsorStart} onChange={setSponsorStart} placeholder="2026-12-31" maxLength={10} />
          <Field label="Last day" value={sponsorEnd} onChange={setSponsorEnd} placeholder="2027-01-31" maxLength={10} />
          <Button label="Sponsor vendor" onClick={sponsor} disabled={busy || sponsorVendor === '' || !isDay(sponsorStart) || !isDay(sponsorEnd)} />
        </Row>
        <Row>
          <Field label="Most live at once" value={maxSponsored} onChange={(x) => setMaxSponsored(x.replace(/[^0-9]/g, ''))} inputMode="numeric" maxLength={2} />
          <Button label="Save limit" variant="secondary" onClick={saveMaxSponsored} disabled={busy || maxSponsored === ''} />
        </Row>
      </Card>

      <Card title="Leaderboard">""")
p.replace_once(W2, "e.action === 'settings' ? 'Weights changed' : e.action === 'pin' ? 'Vendor pinned' : 'Vendor unpinned'", "e.action === 'settings' ? 'Weights or limits changed' : e.action === 'pin' ? 'Vendor pinned' : e.action === 'unpin' ? 'Vendor unpinned' : e.action === 'sponsor' ? 'Vendor sponsored' : 'Sponsored removed'")
p.apply()
