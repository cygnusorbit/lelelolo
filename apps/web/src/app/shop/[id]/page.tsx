"use client";

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { PublicShopSchema, formatBaht, type PublicShop } from '@lelelolo/types';
import { getClient } from '../../../lib/supabase';
import { H1, H2, Muted, Stack, Card, Notice } from '../../../components/ui';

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
  }, [id]);

  if (error) return <Notice kind="error">{error}</Notice>;
  if (shop === undefined) return <Muted>Loading…</Muted>;
  if (shop === null) return <Notice kind="error">This shop was not found.</Notice>;

  const groups = [...shop.sections.map((s) => ({ key: s.id, title: s.title, items: shop.offers.filter((o) => o.section_id === s.id) })),
    { key: 'other', title: shop.sections.length > 0 ? 'Other' : 'Services and products', items: shop.offers.filter((o) => !shop.sections.some((s) => s.id === o.section_id)) }].filter((g) => g.items.length > 0);
  return (
    <Stack>
      <H1>{shop.shop_name}</H1>
      <Muted>{shop.rating && shop.rating.average !== null ? `Rated ${shop.rating.average} out of 5 by ${shop.rating.count} customers` : 'No reviews yet'} · {shop.online ? 'Open now' : 'Closed right now'}</Muted>
      {shop.description ? <p>{shop.description}</p> : null}
      <Muted>{shop.comes_to_you ? 'Comes to you.' : 'Visit the shop.'}{shop.address ? ` Address: ${shop.address}` : ''}</Muted>
      {groups.map((g) => (
        <Card key={g.key}>
          <H2>{g.title}</H2>
          {g.items.map((o) => <div key={o.id}>{o.title} · {formatBaht(o.price_minor)}{o.sold_out ? ' (sold out)' : ''}</div>)}
        </Card>
      ))}
      <Card>
        <H2>Opening hours</H2>
        {shop.schedule.length === 0 ? <Muted>Not set yet.</Muted> : [...shop.schedule].sort((a, b) => a.weekday - b.weekday).map((s, i) => <div key={i}>{DAY[s.weekday]} {s.start} to {s.end}</div>)}
      </Card>
      <Muted>To order, open the lelelolo app and search for this shop.</Muted>
    </Stack>
  );
}
