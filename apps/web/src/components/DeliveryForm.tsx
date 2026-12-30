'use client';
import { deliveryModes, type DeliveryDraft } from '@lelelolo/types';
import { Field, Muted, Row, Select } from './ui';

const MODE = { fixed: 'Fixed fee', distance: 'By distance' } as const;

/** The boxes of a Delivery fee (Vendor rules): the same ones as in the vendor app. Empty boxes mean none. */
export const DeliveryForm = ({ draft, currency, onChange }: { draft: DeliveryDraft; currency: string; onChange: (d: DeliveryDraft) => void }) => {
  const money = (label: string, key: 'fee' | 'perKm' | 'freeOver' | 'minOrder') => (
    <Field kind="money" currency={currency} label={`${label} (${currency})`} value={draft[key]} onChange={(v) => onChange({ ...draft, [key]: v })} inputMode="decimal" maxLength={12} />
  );
  return (
    <>
      <Row>
        <Select label="Delivery fee" value={draft.mode} onChange={(v) => onChange({ ...draft, mode: v === 'distance' ? 'distance' : 'fixed' })} options={deliveryModes.map((m) => ({ value: m, label: MODE[m] }))} />
        {money(draft.mode === 'fixed' ? 'Fixed fee' : 'Starting price', 'fee')}
        {draft.mode === 'distance' ? money('Price per km', 'perKm') : null}
        {money('Free delivery over', 'freeOver')}
        <Field label="Delivery distance limit (km)" value={draft.limitKm} onChange={(v) => onChange({ ...draft, limitKm: v.replace(/[^0-9.]/g, '') })} inputMode="decimal" maxLength={5} />
        {money('Minimum order', 'minOrder')}
      </Row>
      {draft.mode === 'distance' ? <Muted>Measured in a straight line from the shop. A km that is started counts as a whole km. A shop without a location is skipped.</Muted> : null}
    </>
  );
};
