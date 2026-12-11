"""Fix: the completion card was titled "Completion confirmed" even when nothing was confirmed, and it still asked for a
code on an order that is already done. Follows: TrustViews CompletionCard, i18n catalog."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("2026-12-11_71_completion-card")
p.add("trust.done.confirmTitle", "Confirm the job is done", "ยืนยันว่างานเสร็จแล้ว")
T = "packages/ui/src/TrustViews.tsx"
p.replace_once(T, "  if (!jobStarted(order) || order.status === 'cancelled') return null;\n  return (\n    <Card>\n      <Text accessibilityRole=\"header\" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '600' }}>{t('trust.done.confirmed')}</Text>",
"  if (!jobStarted(order) || order.status === 'cancelled') return null;\n  // A finished order that was never confirmed has nothing left to confirm.\n  if (order.status === 'done' && !order.completionConfirmed) return null;\n  return (\n    <Card>\n      <Text accessibilityRole=\"header\" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '600' }}>{order.completionConfirmed ? t('trust.done.confirmed') : t('trust.done.confirmTitle')}</Text>")
p.finish()
