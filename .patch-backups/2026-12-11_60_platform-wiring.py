"""Phase 9 (wiring): Safety card (report/block) on order screens, Settings and Notifications entry points, Stack titles, 'Beta' note comes from SettingsPanel.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_60_platform-wiring.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("2026-12-11_60_platform-wiring")

SAFETY = r'''import { ReportBlockCard } from '@lelelolo/ui';
import { useApis } from '../state/%STATE%';

/** Report or block the other person on an order. They are checked again by the server; the person only sees the plain-language result. */
export const Safety = ({ otherUserId }: { otherUserId: string }) => {
  const apis = useApis();
  if (!apis) return null;
  return (
    <ReportBlockCard
      onReport={(reason) => apis.platform.reportContent('user', otherUserId, reason)}
      onBlock={() => apis.platform.blockUser(otherUserId)}
    />
  );
};
'''
p.create("apps/customer/src/components/Safety.tsx", SAFETY.replace('%STATE%', 'session'))
p.create("apps/vendor/src/components/Safety.tsx", SAFETY.replace('%STATE%', 'AuthProvider'))

p.replace_once("apps/customer/app/orders/[id].tsx", "import { OrderReview } from '../../src/components/OrderReview';", "import { OrderReview } from '../../src/components/OrderReview';\nimport { Safety } from '../../src/components/Safety';")
p.replace_once("apps/customer/app/orders/[id].tsx", "      {customerCanCancel(order.status) ?", "      <Safety otherUserId={order.vendorId} />\n      {customerCanCancel(order.status) ?")
p.replace_once("apps/vendor/app/orders/[id].tsx", "import { RateCustomer } from '../../src/components/RateCustomer';", "import { RateCustomer } from '../../src/components/RateCustomer';\nimport { Safety } from '../../src/components/Safety';")
p.replace_once("apps/vendor/app/orders/[id].tsx", "      {conversationId ? <Button label={t('vd.chatCustomer')}", "      <Safety otherUserId={order.customerId} />\n      {conversationId ? <Button label={t('vd.chatCustomer')}")

p.replace_once("apps/customer/app/_layout.tsx", """        <Stack.Screen name="requests/index" options={{ title: t('c.title.myRequests') }} />""", """        <Stack.Screen name="requests/index" options={{ title: t('c.title.myRequests') }} />
        <Stack.Screen name="settings" options={{ title: t('plat.settings') }} />
        <Stack.Screen name="notifications" options={{ title: t('plat.notifications') }} />""")
p.replace_once("apps/vendor/app/_layout.tsx", """          <Stack.Screen name="reviews" options={{ title: t('review.title') }} />""", """          <Stack.Screen name="reviews" options={{ title: t('review.title') }} />
          <Stack.Screen name="settings" options={{ title: t('plat.settings') }} />
          <Stack.Screen name="notifications" options={{ title: t('plat.notifications') }} />""")

# entry points: customer "My orders" screen, vendor home
p.replace_once("apps/customer/app/orders/index.tsx", "      <LanguageToggle />\n", "      {configured && status === 'signed_in' ? <Button label={t('plat.notifications')} variant=\"secondary\" onPress={() => router.push('/notifications')} /> : null}\n      {configured && status === 'signed_in' ? <Button label={t('plat.settings')} variant=\"secondary\" onPress={() => router.push('/settings')} /> : null}\n      <LanguageToggle />\n")
p.replace_once("apps/vendor/app/index.tsx", "        <Button label={t('review.title')} onPress={() => router.push('/reviews')} />\n", "        <Button label={t('review.title')} onPress={() => router.push('/reviews')} />\n        <Button label={t('plat.notifications')} variant=\"secondary\" onPress={() => router.push('/notifications')} />\n        <Button label={t('plat.settings')} variant=\"secondary\" onPress={() => router.push('/settings')} />\n")
p.finish()
print("\n".join(p.notes))
