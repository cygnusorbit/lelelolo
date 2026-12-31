import type { ReactNode } from 'react';
import { Pressable, Text, View } from 'react-native';
import { labelMap, translate } from '@lelelolo/i18n';
import { spacing, nativeText } from '@lelelolo/tokens';
import { formatMoney, formatOrderTime, orderStatusText, paymentLabel, type ExtraView, type OrderItemView, type OrderView, type RequestView } from '@lelelolo/types';
import { Button } from './Button';
import { Card } from './Card';
import { H2, Muted } from './Typography';


/** One row in an orders list (same for customers and vendors). */
export const OrderListItem = ({ order, title, onPress }: { order: OrderView; title: string; onPress: () => void }) => (
  <Pressable accessibilityRole="button" accessibilityLabel={`${title}, ${orderStatusText(order)}`} onPress={onPress}>
    <Card>
      <H2>{title}</H2>
      <Text style={{ ...nativeText.body }}>{orderStatusText(order)} · {formatMoney(order.totalMinor, order.currency)}</Text>
      <Muted>{formatOrderTime(order) ?? translate('order.noTimeBooked')} · {paymentLabel[order.paymentMethod]}</Muted>
    </Card>
  </Pressable>
);

/** One row in the customer's requests list. */
export const RequestListItem = ({ request, title, statusText, onPress }: { request: RequestView; title: string; statusText: string; onPress: () => void }) => (
  <Pressable accessibilityRole="button" accessibilityLabel={`${title}, ${statusText}`} onPress={onPress}>
    <Card>
      <H2>{title}</H2>
      <Text style={{ ...nativeText.body }}>{statusText}{request.budgetMinor !== null ? ` · ${translate('request.budget', { amount: formatMoney(request.budgetMinor, request.currency) })}` : ''}</Text>
      <Muted>{request.note.trim() === '' ? translate('request.noDetails') : request.note} · {paymentLabel[request.paymentMethod]}</Muted>
    </Card>
  </Pressable>
);

/** The Address details of a delivery, to read (vendor and driver; the customer once they can no longer change). Undefined while loading shows nothing. */
export const AddressDetailsCard = ({ details, error }: { details: string | null | undefined; error?: string | null }) => (details === undefined && !error ? null : (
  <Card>
    <H2>{translate('addr.title')}</H2>
    {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text>
      : details ? <Text selectable style={{ ...nativeText.body }}>{details}</Text> : <Muted>{translate('addr.none')}</Muted>}
  </Card>
));

export type OrderDetailViewProps = {
  order: OrderView;
  items: readonly OrderItemView[];
  extras: readonly ExtraView[];
  /** Buttons shown under a still-open extra charge (the customer approves or declines). */
  extraActions?: (extra: ExtraView) => ReactNode;
  /** Share the Booking ID (the share sheet has Copy). */
  onShareId?: () => void;
};

/** The short Booking ID shown to people: the first 8 characters of the order id, upper case. */
export const bookingId = (orderId: string): string => orderId.replace(/-/g, '').slice(0, 8).toUpperCase();

const extraStatusLabel = labelMap({ proposed: 'extra.proposed', approved: 'extra.approved', declined: 'extra.declined' });

/** Status, what was ordered, extra charges and the total. The total is the locked price plus approved extras only. */
export const OrderDetailView = ({ order, items, extras, extraActions, onShareId }: OrderDetailViewProps) => (
  <View style={{ gap: spacing.md }}>
    <Card>
      <H2>{orderStatusText(order)}</H2>
      <Muted>{formatOrderTime(order) ?? translate('order.noTimeBooked')}</Muted>
      <Muted>{translate('order.payWith', { method: paymentLabel[order.paymentMethod] })}</Muted>
      <Muted>{translate('order.bookingId', { id: bookingId(order.id) })}</Muted>
      {onShareId ? <Button label={translate('order.shareId')} variant="secondary" onPress={onShareId} /> : null}
    </Card>
    <Card>
      <H2>{translate('order.ordered')}</H2>
      {items.length === 0 ? <Muted>{translate('order.noItems')}</Muted> : null}
      {items.map((i) => (
        <View key={i.id}>
          <Text style={{ ...nativeText.body }}>{i.quantity} × {i.title} · {formatMoney(i.priceMinor * i.quantity, order.currency)}</Text>
          {i.choices ? <Muted>{i.choices}</Muted> : null}
        </View>
      ))}
      {order.deliveryFeeMinor > 0 ? <Text style={{ ...nativeText.body }}>{translate('order.deliveryFee')} · {formatMoney(order.deliveryFeeMinor, order.currency)}</Text> : null}
    </Card>
    {extras.length > 0 ? (
      <Card>
        <H2>{translate('order.extraCharges')}</H2>
        {extras.map((x) => (
          <View key={x.id} style={{ gap: spacing.sm }}>
            <Text style={{ ...nativeText.body }}>{x.description} · {formatMoney(x.amountMinor, order.currency)}</Text>
            <Muted>{extraStatusLabel[x.status]}</Muted>
            {x.status === 'proposed' ? extraActions?.(x) : null}
          </View>
        ))}
      </Card>
    ) : null}
    <Card>
      <Text style={{ ...nativeText.h1 }}>{translate('order.total', { amount: formatMoney(order.totalMinor, order.currency) })}</Text>
      <Muted>{translate('order.priceLocked')}</Muted>
    </Card>
  </View>
);
