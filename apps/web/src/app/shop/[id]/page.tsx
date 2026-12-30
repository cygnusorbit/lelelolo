"use client";

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { PublicShopSchema, deliveryFacts, formatMoney, toDeliverySettings, itemTypes, toItemType, type ItemType, type PublicShop } from '@lelelolo/types';
import { getClient } from '../../../lib/supabase';
import { radius, sizes, spacing, fontWeights } from '@lelelolo/tokens';
import { readableOn } from '@lelelolo/types';
import { H1, H2, Muted, Row, Stack, Card, Notice } from '../../../components/ui';

const imageUrl = (path: string): string => getClient()?.storage.from('vendor-photos').getPublicUrl(path).data.publicUrl ?? '';
const PART: Readonly<Record<ItemType, string>> = { service: 'Services', product: 'Products' };
const DAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

/** The public face of a shop: anyone can open it without signing in. Orders are placed in the app. */
export default function ShopPage() {
  const { id } = useParams<{ id: string }>();
  const [shop, setShop] = useState<PublicShop | null | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const client = getClient();
    if (!client) { setError('This website is not connected to the database yet.'); return; }
    void client.rpc('public_shop', { p_vendor: id }).then(({ data, error: e }) => {
      if (e) { setError('The shop could not be loaded.'); return; }
      if (data === null) { setShop(null); return; }
      const parsed = PublicShopSchema.safeParse(data);
      if (parsed.success) setShop(parsed.data); else setError('The shop could not be loaded.');
    });
    // One visit per shop per browser tab session; the counter keeps no name or address.
    try {
      const key = `visit:${id}`;
      if (!window.sessionStorage.getItem(key)) { window.sessionStorage.setItem(key, '1'); void client.rpc('record_shop_visit', { p_vendor: id }); }
    } catch { /* storage blocked: skip counting rather than count every reload */ }
  }, [id]);

  if (error) return <Notice kind="error">{error}</Notice>;
  if (shop === undefined) return <Muted>Loading…</Muted>;
  if (shop === null) return <Notice kind="error">This shop was not found.</Notice>;

  // Services and Products are two separate parts; the shop's own sections group the items inside each.
  const parts = itemTypes.map((type) => {
    const items = shop.offers.filter((o) => toItemType(o.type) === type);
    const groups = [...shop.sections.map((s) => ({ key: s.id, title: s.title, items: items.filter((o) => o.section_id === s.id) })),
      { key: 'other', title: shop.sections.length > 0 ? 'Other' : '', items: items.filter((o) => !shop.sections.some((s) => s.id === o.section_id)) }].filter((g) => g.items.length > 0);
    return { type, groups };
  }).filter((p) => p.groups.length > 0);
  return (
    <Stack>
      {shop.banner_path ? <img alt="" src={imageUrl(shop.banner_path)} style={{ width: '100%', maxHeight: 220, objectFit: 'cover', borderRadius: radius.md }} /> : null}
      {shop.theme_color ? <div style={{ background: shop.theme_color, color: readableOn(shop.theme_color), padding: spacing.md, borderRadius: radius.md, fontWeight: fontWeights.bold }}>{shop.shop_name}</div> : null}
      <Row>
        {shop.logo_path ? <img alt="" src={imageUrl(shop.logo_path)} style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, objectFit: 'cover', borderRadius: radius.pill }} /> : null}
        <H1>{shop.shop_name}</H1>
        {shop.verified ? <Muted>✓ Verified vendor</Muted> : null}
        {shop.founding ? <Muted>★ Founding vendor</Muted> : null}
      </Row>
      <Muted>{shop.rating && shop.rating.average !== null ? `Rated ${shop.rating.average} out of 5 by ${shop.rating.count} customers` : 'No reviews yet'} · {shop.online ? 'Open now' : 'Closed right now'}</Muted>
      {shop.description ? <p>{shop.description}</p> : null}
      <Muted>{shop.comes_to_you ? 'Comes to you.' : 'Visit the shop.'}{shop.address ? ` Address: ${shop.address}` : ''}</Muted>
      {shop.delivery && shop.currency ? <Muted>{deliveryFacts(toDeliverySettings({ ...shop.delivery, currency: shop.currency })).join(' · ')}</Muted> : null}
      {parts.map((p) => (
        <Card key={p.type}>
          <H2>{PART[p.type]}</H2>
          {p.groups.map((g) => (
            <div key={g.key}>
              {g.title ? <Muted>{g.title}</Muted> : null}
              {g.items.map((o) => <div key={o.id}>{o.title} · {o.discount_price_minor != null ? <><b>{formatMoney(o.discount_price_minor, shop.currency)}</b> <s>{formatMoney(o.price_minor, shop.currency)}</s>{o.discount_percent ? ` -${o.discount_percent}%` : ''}</> : formatMoney(o.price_minor, shop.currency)}{o.sold_out ? ' (sold out)' : ''}{(o.options ?? []).map((x) => <Muted key={x.title}>{x.title}: {x.choices.map((c) => (c.extra_minor > 0 ? `${c.title} +${formatMoney(c.extra_minor, shop.currency)}` : c.title)).join(', ')}</Muted>)}</div>)}
            </div>
          ))}
        </Card>
      ))}
      <Card title="Opening hours">
        {shop.schedule.length === 0 ? <Muted>Not set yet.</Muted> : [...shop.schedule].sort((a, b) => a.weekday - b.weekday).map((s, i) => <div key={i}>{DAY[s.weekday]} {s.start} to {s.end}</div>)}
      </Card>
      <Muted>To order, open the lelelolo app and search for this shop.</Muted>
    </Stack>
  );
}
