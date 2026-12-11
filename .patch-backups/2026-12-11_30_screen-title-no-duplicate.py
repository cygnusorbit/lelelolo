"""Every screen with a native header showed its title twice (header and a big heading from Screen).
Root cause: Screen always printed `title`. Fix: title is optional; screens whose Screen title equals the header title no longer pass it.
Kept on purpose: Look Around (no header), the vendor home (shop name), "Order from <shop>" (more than the header says).
Run: python3 .patch-backups/2026-12-11_30_screen-title-no-duplicate.py   (LELELOLO_ROOT overrides the repo folder)"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch, ROOT

p = Patch("screen-title-no-duplicate")

def replace_n(rel, old, new, n):
    path = ROOT / rel
    cur = p._current(path)
    found = cur.count(old)
    if found == 0 and cur.count(new) >= 1:
        p.notes.append(f"skip (already applied): {rel}")
        return
    if found != n:
        p.abort(f"{rel}: expected {n} x {old!r}, found {found}")
    p._set(path, cur.replace(old, new))

# 1. Screen: heading only when a title is passed.
p.replace_once(
    "packages/ui/src/ToggleSwitch.tsx",
    "export const Screen = ({ title, children, scroll = false }: { title: string; children?: React.ReactNode; scroll?: boolean }) => {\n  const body = (\n    <>\n      <Text style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: '700' }}>{title}</Text>\n",
    "/** Pass `title` only when it adds something the native header does not already show (a screen without a header, a shop name). */\nexport const Screen = ({ title, children, scroll = false }: { title?: string; children?: React.ReactNode; scroll?: boolean }) => {\n  const body = (\n    <>\n      {title ? <Text style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: '700' }}>{title}</Text> : null}\n",
)

# 2. Screens whose Screen title equals the header title in app/_layout.tsx.
C = "apps/customer/app/"
V = "apps/vendor/app/"
for rel, old, new, n in [
    (C + "order/[vendorId].tsx", '<Screen title="Order">', "<Screen>", 3),
    (C + "sign-in.tsx", '<Screen title="Sign in">', "<Screen>", 1),
    (C + "request/new.tsx", '<Screen title="Request now">', "<Screen>", 1),
    (C + "request/new.tsx", '<Screen title="Request now" scroll>', "<Screen scroll>", 1),
    (C + "request/[id].tsx", '<Screen title="Request">', "<Screen>", 1),
    (C + "request/[id].tsx", '<Screen title="Request" scroll>', "<Screen scroll>", 1),
    (C + "orders/index.tsx", '<Screen title="My orders" scroll>', "<Screen scroll>", 1),
    (C + "orders/[id].tsx", '<Screen title="Order">', "<Screen>", 1),
    (C + "orders/[id].tsx", '<Screen title="Order" scroll>', "<Screen scroll>", 1),
    (V + "requests.tsx", '<Screen title="Requests" scroll>', "<Screen scroll>", 1),
    (V + "catalog.tsx", '<Screen title="Services and products" scroll>', "<Screen scroll>", 1),
    (V + "schedule.tsx", '<Screen title="Weekly hours" scroll>', "<Screen scroll>", 1),
    (V + "profile.tsx", '<Screen title="Shop profile" scroll>', "<Screen scroll>", 1),
    (V + "orders/index.tsx", '<Screen title="Orders" scroll>', "<Screen scroll>", 1),
    (V + "orders/[id].tsx", '<Screen title="Order">', "<Screen>", 1),
    (V + "orders/[id].tsx", '<Screen title="Order" scroll>', "<Screen scroll>", 1),
    (V + "sign-in.tsx", '<Screen title="Sign in">', "<Screen>", 1),
]:
    replace_n(rel, old, new, n)

p.apply()
