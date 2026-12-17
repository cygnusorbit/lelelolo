"""Patch 263 (Offer cards, phase 3): Country settings page gets the Master's switch and limit for the Home row Offer cards (follows the existing Basics editor; Switch is the website's toggle-slide)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("263_offer_cards_country_fields")
W = "apps/web/src/app/admin/countries/page.tsx"
p.replace_once(W, "import { Button, Card, Field, Muted, Notice, Row, Select, Table } from", "import { Button, Card, Field, Muted, Notice, Row, Select, Switch, Table } from")
p.replace_once(W, "distance_unit: 'km' | 'mi' };", "distance_unit: 'km' | 'mi'; offer_cards_enabled: boolean; offer_cards_limit: number };")
p.replace_once(W, "type Basics = { currency: string; language: string; timeZone: string; phoneCode: string; dateFormat: string; distanceUnit: string };", "type Basics = { currency: string; language: string; timeZone: string; phoneCode: string; dateFormat: string; distanceUnit: string; offerCards: boolean; offerCardsLimit: string };")
p.replace_once(W, "date_format, distance_unit').order('name_en')", "date_format, distance_unit, offer_cards_enabled, offer_cards_limit').order('name_en')")
p.replace_once(W, "dateFormat: c.date_format, distanceUnit: c.distance_unit } : null);", "dateFormat: c.date_format, distanceUnit: c.distance_unit, offerCards: c.offer_cards_enabled, offerCardsLimit: String(c.offer_cards_limit) } : null);")
p.replace_once(W, "    if (!client || !edit || editFor === '' || !PHONE_CODE.test(edit.phoneCode.trim())) return;\n", "    if (!client || !edit || editFor === '' || !PHONE_CODE.test(edit.phoneCode.trim()) || !limitOk(edit.offerCardsLimit)) return;\n")
p.replace_once(W, "distance_unit: edit.distanceUnit }).eq('id', editFor)", "distance_unit: edit.distanceUnit, offer_cards_enabled: edit.offerCards, offer_cards_limit: Number(edit.offerCardsLimit) }).eq('id', editFor)")
p.replace_once(W, "const BLANK = {", "/** The Home row Offer cards shows between 1 and 30 cards (the database checks the same). */\nconst limitOk = (text: string) => /^\\d+$/.test(text) && Number(text) >= 1 && Number(text) <= 30;\nconst BLANK = {")
p.replace_once(W, "              <Row><Button label=\"Save basics\" onClick={() => { void saveBasics(); }} disabled={busy || !PHONE_CODE.test(edit.phoneCode.trim())} /></Row>",
"              <Row>\n                <Switch label=\"Show Offer cards on Home\" value={edit.offerCards} onChange={(v) => setEdit({ ...edit, offerCards: v })} />\n                <Field label=\"Offer cards: most cards shown (1 to 30)\" kind=\"integer\" value={edit.offerCardsLimit} onChange={(v) => setEdit({ ...edit, offerCardsLimit: v })} maxLength={2} />\n              </Row>\n              <Row><Button label=\"Save basics\" onClick={() => { void saveBasics(); }} disabled={busy || !PHONE_CODE.test(edit.phoneCode.trim()) || !limitOk(edit.offerCardsLimit)} /></Row>")
# test of the card mapping
T = "packages/types/src/shopfront.test.ts"
p.replace_once(T, "import { PublicShopSchema,", "import { OfferCardRowSchema, toOfferCard, PublicShopSchema,")
p.replace_once(T, "  it('validates the public shop shape', () => {", """  it('reads an Offer card row from the database', () => {
    const row = { offer_id: ID, vendor_id: ID2, shop_name: 'Shop', title: 'Fix tap', price_minor: 30000, discount_price_minor: 20000, discount_ends_on: null, photo_path: null, discount_percent: 33, distance_m: 455 };
    expect(toOfferCard(OfferCardRowSchema.parse(row))).toEqual({ offerId: ID, vendorId: ID2, shopName: 'Shop', title: 'Fix tap', priceMinor: 30000, payMinor: 20000, discountPercent: 33, photoPath: null, distanceM: 455 });
    expect(toOfferCard(OfferCardRowSchema.parse({ ...row, distance_m: null, discount_percent: undefined })).distanceM).toBeNull();
    expect(OfferCardRowSchema.safeParse({ ...row, discount_price_minor: 'x' }).success).toBe(false);
  });
  it('validates the public shop shape', () => {""")
p.apply()
