import * as ImagePicker from 'expo-image-picker';
import { useState } from 'react';
import { Image, Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, radius } from '@lelelolo/tokens';
import { offerPrice, type ItemType } from '@lelelolo/types';
import { Button, Card, confirmAction, PriceTag, Screen, ToggleSwitch } from '@lelelolo/ui';
import { formatMoney, isSameOffer, moveToProducts, needsNewPrice, type OfferDraft } from '@lelelolo/vendor-core';
import { useApis, useAuth } from '../state/AuthProvider';
import { useVendor } from '../state/VendorProvider';
import { ItemForm, LOCATION_LABEL } from './ItemForm';

/** The vendor's Services or Products: the list, and a form to add one. Every change is saved on its own. */
export const ItemManager = ({ type }: { type: ItemType }) => {
  const t = useT();
  const { state, dispatch, sync } = useVendor();
  const apis = useApis();
  const { userId } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState<OfferDraft | null>(null);
  const [added, setAdded] = useState(0); // a new key empties the form after each item added
  const isProduct = type === 'product';
  const currency = sync.shopCurrency?.currency ?? null;
  const items = state.offers.filter((o) => o.type === type);

  const act = async (job: () => Promise<string | null>): Promise<string | null> => {
    setBusy(true); setError(null);
    const problem = await job();
    setBusy(false);
    return problem;
  };
  const change = async (before: OfferDraft, next: OfferDraft) => { setError(await act(() => sync.saveItem(next, before))); };

  const changePhoto = async (o: OfferDraft) => {
    const offerId = o.id;
    if (!apis || !userId || !offerId) return;
    setError(null);
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) { setError(t('vp.allowPhotos')); return; }
    const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], allowsEditing: true, aspect: [4, 3], quality: 0.7 });
    const uri = res.assets?.[0]?.uri;
    if (res.canceled || !uri) return;
    setError(await act(async () => {
      const r = await apis.shopFront.uploadOfferPhoto(userId, offerId, uri);
      if (r.ok) dispatch({ type: 'change_offer', before: o, offer: { ...o, photoPath: r.data } });
      return r.ok ? null : r.message;
    }));
  };
  const removePhoto = async (o: OfferDraft) => {
    const offerId = o.id;
    if (!apis || !offerId) return;
    setError(await act(async () => {
      const r = await apis.shopFront.clearOfferPhoto(offerId);
      if (r.ok) dispatch({ type: 'change_offer', before: o, offer: { ...o, photoPath: null } });
      return r.ok ? null : r.message;
    }));
  };
  const remove = async (o: OfferDraft) => {
    if (await confirmAction(o.title, t('vc.removeAsk'), t('vc.remove'))) setError(await act(() => sync.removeItem(o)));
  };
  const move = async (o: OfferDraft) => {
    if (await confirmAction(t('vc.moveToProducts'), t('vc.moveToProducts.help'), t('vc.moveToProducts'))) await change(o, moveToProducts(o));
  };

  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {items.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t(isProduct ? 'vc.noProducts' : 'vc.noServices')}</Text> : null}
      {items.map((o, i) => {
        const price = offerPrice(o.priceMinor, o.discountPriceMinor, o.discountEndsOn);
        const facts = [
          `${o.priceIsFrom ? t('vc.from') : ''}${formatMoney(price.payMinor, o.currency ?? currency)}${!isProduct && o.durationMinutes ? t('vc.minShort', { n: o.durationMinutes }) : ''}`,
          LOCATION_LABEL[o.serviceLocation],
          ...(o.options ?? []).map((g) => g.title),
          ...(o.stock != null ? [`${t('shop.stock')}: ${o.stock}`] : []),
        ];
        const stale = needsNewPrice(o, currency);
        if (editing && isSameOffer(editing, o)) {
          return (
            <Card key={o.id ?? `draft-${i}`}>
              <ItemForm type={type} item={editing} currency={currency} busy={busy} onCancel={() => setEditing(null)}
                onSave={async (next) => { const problem = await act(() => sync.saveItem(next, editing)); if (!problem) setEditing(null); return problem; }} />
            </Card>
          );
        }
        return (
          <Card key={o.id ?? `draft-${i}`}>
            {apis && o.photoPath ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.shopFront.imageUrl(o.photoPath) }} style={{ width: '100%', aspectRatio: 4 / 3, borderRadius: radius.md, backgroundColor: colors.border }} /> : null}
            <Text style={{ ...nativeText.h2 }}>{o.title}</Text>
            {price.discounted ? <PriceTag normal={formatMoney(o.priceMinor, o.currency ?? currency)} percent={price.percent} /> : null}
            <Text style={{ ...nativeText.bodyMuted }}>{facts.join(' · ')}</Text>
            {stale ? <Text style={{ ...nativeText.error }}>{t('vc.needsPrice', { currency: currency ?? '', amount: formatMoney(o.priceMinor, o.currency) })}</Text> : null}
            <ToggleSwitch label={o.active ? t('vc.shown') : t('vc.hidden')} value={o.active} disabled={busy || stale} onValueChange={(active) => { void change(o, { ...o, active }); }} />
            <Button label={t(isProduct ? 'vc.editProduct' : 'vc.editService')} variant="secondary" disabled={busy} onPress={() => setEditing(o)} />
            {o.id ? (
              <>
                <Button label={o.photoPath ? t('vc.photo.change') : t('vc.photo.add')} variant="secondary" disabled={busy} onPress={() => { void changePhoto(o); }} />
                {o.photoPath ? <Button label={t('vc.photo.remove')} variant="secondary" disabled={busy} onPress={() => { void removePhoto(o); }} /> : null}
              </>
            ) : <Text style={{ ...nativeText.caption }}>{t('vc.photo.saveFirst')}</Text>}
            {isProduct || stale ? null : <Button label={t('vc.moveToProducts')} variant="secondary" disabled={busy} onPress={() => { void move(o); }} />}
            <Button label={t('vc.remove')} variant="secondary" disabled={busy} onPress={() => { void remove(o); }} />
          </Card>
        );
      })}
      <Card>
        <ItemForm key={added} type={type} currency={currency} busy={busy} onSave={async (next) => { const problem = await act(() => sync.saveItem(next)); if (!problem) setAdded((n) => n + 1); return problem; }} />
      </Card>
    </Screen>
  );
};
