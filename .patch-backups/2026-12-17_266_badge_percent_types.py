"""Patch 266: percent values passed to translate() must be numbers (tsc): use ?? 0 after the truthy check."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("266_badge_percent_types")
p.replace_once("apps/customer/app/look-around.tsx", "t('v.offerTagPercent', { n: offerShops.get(selected.id) })", "t('v.offerTagPercent', { n: offerShops.get(selected.id) ?? 0 })")
p.replace_once("apps/customer/src/components/VendorGrid.tsx", "translate('v.offerTagPercent', { n: offerShops.get(item.id) })", "translate('v.offerTagPercent', { n: offerShops.get(item.id) ?? 0 })")
p.replace_once("apps/customer/src/home/CustomerWidgets.tsx", "t('price.off', { n: percents[c.id] })", "t('price.off', { n: percents[c.id] ?? 0 })")
p.apply()
