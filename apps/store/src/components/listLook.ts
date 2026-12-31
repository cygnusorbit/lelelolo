import { colors, mixHex } from '@lelelolo/tokens';
import type { StoreList } from '@lelelolo/types';
import type { IconName } from '@lelelolo/ui';

/** The icon and colour of each list, so staff know a list from across the kitchen: accent for the top line, soft for its title bar, tint for the column behind the cards. A function, because an admin's palette can change the colours. */
export const listLook = (list: StoreList, kitchen: boolean): { icon: IconName; accent: string; soft: string; tint: string } => {
  const look = {
    new: { icon: 'notifications-outline', accent: colors.primaryInk },
    preparing: { icon: kitchen ? 'restaurant-outline' : 'cube-outline', accent: colors.warning },
    ready: { icon: 'bag-handle-outline', accent: colors.success },
    on_my_way: { icon: 'bicycle-outline', accent: colors.sponsored },
    declined: { icon: 'close-circle-outline', accent: colors.textMuted },
  } as const satisfies Record<StoreList, { icon: IconName; accent: string }>;
  const { icon, accent } = look[list];
  return { icon, accent, soft: mixHex(accent, colors.background, 0.82), tint: mixHex(accent, colors.background, 0.9) };
};
