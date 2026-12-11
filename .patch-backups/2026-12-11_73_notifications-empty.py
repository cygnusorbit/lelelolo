"""Notifications empty state was one tiny grey line on a blank page. Uses the existing Card, Heading and Note."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch
p = I18nPatch("2026-12-11_73_notifications-empty")
p.add("plat.notif.emptyHelp", "Updates about your orders and messages will show up here.", "ข้อมูลอัปเดตเกี่ยวกับออเดอร์และข้อความของคุณจะแสดงที่นี่")
p.replace_once("packages/ui/src/PlatformViews.tsx", "  if (items.length === 0) return <Note text={t('plat.notif.empty')} />;",
"  if (items.length === 0) return <Card><Heading text={t('plat.notif.empty')} /><Note text={t('plat.notif.emptyHelp')} /></Card>;")
p.finish()
