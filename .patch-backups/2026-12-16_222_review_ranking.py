"""Patch 222: review ranking (migration 0063): Top rated badge in the app, extra weights, stars and leaderboard on the Master Ranking page."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("222_review_ranking")
p.replace_once("packages/discovery/src/rows.ts", "pinned: z.boolean() });", "pinned: z.boolean(), top_rated: z.boolean().optional() });")
p.replace_once("packages/discovery/src/rows.ts", "pinned: rank.get(v.id)?.pinned === true,\n", "pinned: rank.get(v.id)?.pinned === true, topRated: rank.get(v.id)?.top_rated === true,\n")
p.replace_once("packages/discovery/src/search.ts", "  pinned?: boolean;\n};", "  pinned?: boolean;\n  /** One of the best in its category and territory by weighted stars (migration 0063): shows the Top rated badge. */\n  topRated?: boolean;\n};")
p.replace_once("apps/customer/src/components/VendorCard.tsx", "{vendor.founding ? translate('v.founding') : ''}</Text>", "{vendor.founding ? translate('v.founding') : ''}{vendor.topRated ? translate('v.topRated') : ''}</Text>")
p.replace_once("packages/i18n/src/messages/en.ts", "  'v.founding': ' · Founding vendor',", "  'v.founding': ' · Founding vendor',\n  'v.topRated': ' · Top rated',")
p.replace_once("packages/i18n/src/messages/th.ts", "  'v.founding': ' · ผู้ร่วมก่อตั้ง',", "  'v.founding': ' · ผู้ร่วมก่อตั้ง',\n  'v.topRated': ' · คะแนนสูงสุด',")
W = "apps/web/src/app/admin/ranking/page.tsx"
p.replace_once(W, "max_pins: number };\ntype Preview = { vendor_id: string; shop_name: string; score: number; pinned: boolean };",
 "max_pins: number; weight_reply: number; half_life_days: number; badge_top_n: number; badge_min_reviews: number };\ntype Preview = { vendor_id: string; shop_name: string; score: number; pinned: boolean; stars: number; review_count: number; top_rated: boolean };\ntype Board = { place: number; vendor_id: string; shop_name: string; stars: number; review_count: number };")
p.replace_once(W, "completed_cap, max_pins').single()", "completed_cap, max_pins, weight_reply, half_life_days, badge_top_n, badge_min_reviews').single()")
p.replace_once(W, "cap: '', pins: '' });", "cap: '', pins: '', reply: '', half: '', topN: '', minReviews: '' });\n  const [boardCategory, setBoardCategory] = useState('');\n  const [boardFranchise, setBoardFranchise] = useState('');\n  const categories = useLoad<{ id: string; name: string }[]>(async () => (client ? client.from('categories').select('id, name').order('name') : { data: null, error: { message: 'not connected' } }));\n  const franchises = useLoad<{ id: string; name: string }[]>(async () => (client ? client.from('franchises').select('id, name').eq('is_master', false).order('name') : { data: null, error: { message: 'not connected' } }));\n  const board = useLoad<Board[]>(async () => (client ? client.rpc('leaderboard', { p_category: boardCategory || null, p_franchise: boardFranchise || null, p_limit: 10 }) : { data: null, error: { message: 'not connected' } }), [boardCategory, boardFranchise]);")
p.replace_once(W, "cap: String(s.completed_cap), pins: String(s.max_pins) });", "cap: String(s.completed_cap), pins: String(s.max_pins), reply: String(s.weight_reply), half: String(s.half_life_days), topN: String(s.badge_top_n), minReviews: String(s.badge_min_reviews) });")
p.replace_once(W, "p_max_pins: n(v.pins) }),", "p_max_pins: n(v.pins), p_reply: n(v.reply), p_half_life: n(v.half), p_top_n: n(v.topN), p_min_reviews: n(v.minReviews) }),")
p.replace_once(W, "const refresh = async () => { await Promise.all([settings.reload(), preview.reload(), log.reload()]); };", "const refresh = async () => { await Promise.all([settings.reload(), preview.reload(), log.reload(), board.reload()]); };")
p.replace_once(W, "          <Field label=\"Most pinned vendors\" value={v.pins} onChange={set('pins')} inputMode=\"numeric\" maxLength={2} />\n        </Row>",
 "          <Field label=\"Most pinned vendors\" value={v.pins} onChange={set('pins')} inputMode=\"numeric\" maxLength={2} />\n        </Row>\n        <Muted>Reviews: each review counts for less as it gets older (it halves every number of days below), and for more when it has text or photos. A customer's second and later review of the same vendor counts half. Vendors who reply to reviews (3 or more reviews) get up to the reply points. The Top rated badge goes to the best vendors in each category of each territory who have enough reviews.</Muted>\n        <Row>\n          <Field label=\"Reply to reviews (points)\" value={v.reply} onChange={set('reply')} inputMode=\"numeric\" maxLength={3} />\n          <Field label=\"Review loses half its weight after (days)\" value={v.half} onChange={set('half')} inputMode=\"numeric\" maxLength={4} />\n          <Field label=\"Top rated places per category\" value={v.topN} onChange={set('topN')} inputMode=\"numeric\" maxLength={2} />\n          <Field label=\"Reviews needed for Top rated\" value={v.minReviews} onChange={set('minReviews')} inputMode=\"numeric\" maxLength={4} />\n        </Row>")
p.replace_once(W, "['Vendor', 'Score', 'Pinned', '']", "['Vendor', 'Score', 'Weighted stars', 'Reviews', 'Pinned', 'Top rated', '']")
p.replace_once(W, "[r.shop_name, String(r.score), r.pinned ? 'Pinned' : '—',", "[r.shop_name, String(r.score), r.review_count === 0 ? '—' : String(r.stars), String(r.review_count), r.pinned ? 'Pinned' : '—', r.top_rated ? 'Top rated' : '—',")
p.replace_once(W, "      <Card title=\"Recent changes\">", """      <Card title="Leaderboard">
        <Muted>Vendors ranked by weighted stars, for one category and territory. Only vendors with enough reviews are listed.</Muted>
        <Row>
          <Select label="Category" value={boardCategory} onChange={setBoardCategory} options={[{ value: '', label: 'All categories' }, ...(categories.data ?? []).map((c) => ({ value: c.id, label: c.name }))]} />
          <Select label="Territory" value={boardFranchise} onChange={setBoardFranchise} options={[{ value: '', label: 'All territories' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
        </Row>
        {board.error ? <Notice kind="error">{board.error}</Notice> : null}
        <Table head={['Place', 'Vendor', 'Weighted stars', 'Reviews']} empty="No vendor has enough reviews yet." loading={board.loading} rows={(board.data ?? []).map((b) => [String(b.place), b.shop_name, String(b.stars), String(b.review_count)])} />
      </Card>

      <Card title="Recent changes">""")
p.replace_once(W, "import { Button, Card, Field, Muted, Notice, Row, Table }", "import { Button, Card, Field, Muted, Notice, Row, Select, Table }")
p.apply()
