import { z } from 'zod';

/** Who is on an order, as the database function public.order_people (migration 0048) answers. The customer name is only given to the driver and the Master. */
export const OrderPeopleRowSchema = z.object({
  driver: z.object({ id: z.string().uuid(), name: z.string().nullable() }).nullable(),
  customer: z.object({ name: z.string().nullable() }).nullable(),
});
export type OrderPeopleView = { driver: { id: string; name: string | null } | null; customerName: string | null };
export const toOrderPeopleView = (row: z.infer<typeof OrderPeopleRowSchema>): OrderPeopleView => ({
  driver: row.driver, customerName: row.customer === null ? null : row.customer.name,
});
