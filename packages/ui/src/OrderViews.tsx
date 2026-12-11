import type { ReactNode } from 'react';
import { Pressable, Text, View } from 'react-native';
import { labelMap, translate } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { formatBaht, formatOrderTime, paymentLabel, statusLabel, type ExtraView, type OrderItemView, type OrderView, type RequestView } from '@lelelolo/types';
import { Card } from './Card';

const Muted = ({ children }: { children: ReactNode }) => <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{children}</Text>;
const Heading = ({ children }: { children: ReactNode }) => <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{children}</Text>;

/** One row in an orders list (same for customers and providers). */
export const OrderListItem = ({ order, title, onPress }: { order: OrderView; title: string; onPress: () => void }) => (
  <Pressable accessibilityRole="button" accessibilityLabel={`${title}, ${statusLabel[order.status]}`} onPress={onPress}>
    <Card>
      <Heading>{title}</Heading>
      <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{statusLabel[order.status]} · {formatBaht(order.totalMinor)}</Text>
      <Muted>{formatOrderTime(order) ?? translate('order.noTimeBooked')} · {paymentLabel[order.paymentMethod]}</Muted>
    </Card>
  </Pressable>
);

/** One row in the customer's requests list. */
export const RequestListItem = ({ request, title, statusText, onPress }: { request: RequestView; title: string; statusText: string; onPress: () => void }) => (
  <Pressable accessibilityRole="button" accessibilityLabel={`${title}, ${statusText}`} onPress={onPress}>
    <Card>
      <Heading>{title}</Heading>
      <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{statusText}{request.budgetMinor !== null ? ` · ${translate('request.budget', { amount: formatBaht(request.budgetMinor) })}` : ''}</Text>
      <Muted>{request.note.trim() === '' ? translate('request.noDetails') : request.note} · {paymentLabel[request.paymentMethod]}</Muted>
    </Card>
  </Pressable>
);

export type OrderDetailViewProps = {
  order: OrderView;
  items: readonly OrderItemView[];
  extras: readonly ExtraView[];
  /** Buttons shown under a still-open extra charge (the customer approves or declines). */
  extraActions?: (extra: ExtraView) => ReactNode;
};

const extraStatusLabel = labelMap({ proposed: 'extra.proposed', approved: 'extra.approved', declined: 'extra.declined' });

/** Status, what was ordered, extra charges and the total. The total is the locked price plus approved extras only. */
export const OrderDetailView = ({ order, items, extras, extraActions }: OrderDetailViewProps) => (
  <View style={{ gap: spacing.md }}>
    <Card>
      <Heading>{statusLabel[order.status]}</Heading>
      <Muted>{formatOrderTime(order) ?? translate('order.noTimeBooked')}</Muted>
      <Muted>{translate('order.payWith', { method: paymentLabel[order.paymentMethod] })}</Muted>
    </Card>
    <Card>
      <Heading>{translate('order.ordered')}</Heading>
      {items.length === 0 ? <Muted>{translate('order.noItems')}</Muted> : null}
      {items.map((i) => (
        <Text key={i.id} style={{ color: colors.text, fontSize: fontSizes.body }}>{i.quantity} × {i.title} · {formatBaht(i.priceMinor * i.quantity)}</Text>
      ))}
    </Card>
    {extras.length > 0 ? (
      <Card>
        <Heading>{translate('order.extraCharges')}</Heading>
        {extras.map((x) => (
          <View key={x.id} style={{ gap: spacing.sm }}>
            <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{x.description} · {formatBaht(x.amountMinor)}</Text>
            <Muted>{extraStatusLabel[x.status]}</Muted>
            {x.status === 'proposed' ? extraActions?.(x) : null}
          </View>
        ))}
      </Card>
    ) : null}
    <Card>
      <Text style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: '700' }}>{translate('order.total', { amount: formatBaht(order.totalMinor) })}</Text>
      <Muted>{translate('order.priceLocked')}</Muted>
    </Card>
  </View>
);
