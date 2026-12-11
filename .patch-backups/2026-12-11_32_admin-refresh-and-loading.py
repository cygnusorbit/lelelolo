"""Website admin: (1) the numbers did not change after Approve/Reject because Stats and the provider list loaded separately;
(2) every table said 'No ... here' for a moment while its data was still loading.
Fix at the root: useLoad takes a refreshKey; Table takes `loading`; the provider list tells its page when something changed.
Run: python3 .patch-backups/2026-12-11_32_admin-refresh-and-loading.py   (LELELOLO_ROOT overrides the repo folder)"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("admin-refresh-and-loading")
W = "apps/web/src/"

# useLoad: reload when refreshKey changes.
p.replace_once(W + "lib/useLoad.ts",
    "export const useLoad = <T,>(run: () => PromiseLike<{ data: T | null; error: { message: string } | null }>, enabled = true) => {",
    "export const useLoad = <T,>(run: () => PromiseLike<{ data: T | null; error: { message: string } | null }>, enabled = true, refreshKey?: unknown) => {")
p.replace_once(W + "lib/useLoad.ts",
    "  useEffect(() => { if (enabled) void reload(); }, [enabled, reload]);",
    "  useEffect(() => { if (enabled) void reload(); }, [enabled, reload, refreshKey]);")
p.replace_once(W + "lib/useLoad.ts",
    "/** Runs a query when the page opens and again on demand. Errors are shown in plain words. */",
    "/** Runs a query when the page opens, again on demand, and again whenever refreshKey changes. Errors are shown in plain words. */")

# Table: say Loading instead of the empty text while data is on its way.
p.replace_once(W + "components/ui.tsx",
    "export const Table = ({ head, rows, empty }: { head: readonly string[]; rows: readonly (readonly ReactNode[])[]; empty: string }) => (",
    "export const Table = ({ head, rows, empty, loading = false }: { head: readonly string[]; rows: readonly (readonly ReactNode[])[]; empty: string; loading?: boolean }) => (")
p.replace_once(W + "components/ui.tsx",
    "style={{ padding: spacing.md, color: colors.textMuted }}>{empty}</td>",
    "style={{ padding: spacing.md, color: colors.textMuted }}>{loading ? 'Loading…' : empty}</td>")

# Stats reload on demand.
p.replace_once(W + "components/Stats.tsx",
    "export const Stats = ({ franchiseId }: { franchiseId: string | null }) => {",
    "export const Stats = ({ franchiseId, refreshKey }: { franchiseId: string | null; refreshKey?: number }) => {")
p.replace_once(W + "components/Stats.tsx",
    "    return client.rpc('franchise_stats', { p_franchise: franchiseId });\n  });",
    "    return client.rpc('franchise_stats', { p_franchise: franchiseId });\n  }, true, refreshKey);")

# Provider list: loading text, and tell the page after Approve/Reject.
p.replace_once(W + "components/VendorQueue.tsx",
    "export const VendorQueue = ({ franchiseId }: { franchiseId: string | null }) => {",
    "export const VendorQueue = ({ franchiseId, onChanged }: { franchiseId: string | null; onChanged?: () => void }) => {")
p.replace_once(W + "components/VendorQueue.tsx",
    "  const { data, error, reload } = useLoad<VendorRow[]>(async () => {",
    "  const { data, error, loading, reload } = useLoad<VendorRow[]>(async () => {")
p.replace_once(W + "components/VendorQueue.tsx",
    "to === 'approved' ? 'Approved' : 'Rejected', reload);",
    "to === 'approved' ? 'Approved' : 'Rejected', async () => { await reload(); onChanged?.(); });")
p.replace_once(W + "components/VendorQueue.tsx",
    "        empty=\"No providers here.\"\n",
    "        empty=\"No providers here.\"\n        loading={loading}\n")

# Pages that show Stats next to the list.
p.replace_once(W + "app/admin/page.tsx",
    "'use client';\nimport { Shell }",
    "'use client';\nimport { useState } from 'react';\nimport { Shell }")
p.replace_once(W + "app/admin/page.tsx",
    "export default function AdminHome() {\n  return (",
    "export default function AdminHome() {\n  const [changes, setChanges] = useState(0);\n  return (")
p.replace_once(W + "app/admin/page.tsx",
    "      <Stats franchiseId={null} />\n      <VendorQueue franchiseId={null} />",
    "      <Stats franchiseId={null} refreshKey={changes} />\n      <VendorQueue franchiseId={null} onChanged={() => setChanges((n) => n + 1)} />")
p.replace_once(W + "app/franchise/page.tsx",
    "  const [picked, setPicked] = useState<string>('');\n",
    "  const [picked, setPicked] = useState<string>('');\n  const [changes, setChanges] = useState(0);\n")
p.replace_once(W + "app/franchise/page.tsx",
    "          <Stats key={franchiseId} franchiseId={franchiseId} />\n          <VendorQueue key={`q-${franchiseId}`} franchiseId={franchiseId} />",
    "          <Stats key={franchiseId} franchiseId={franchiseId} refreshKey={changes} />\n          <VendorQueue key={`q-${franchiseId}`} franchiseId={franchiseId} onChanged={() => setChanges((n) => n + 1)} />")

# The other tables: same loading text.
p.replace_once(W + "app/admin/fees/page.tsx", "empty=\"No plans yet.\"", "empty=\"No plans yet.\" loading={plans.loading}")
p.replace_once(W + "app/admin/rewards/page.tsx", "          empty=\"No rules yet.\"\n", "          empty=\"No rules yet.\"\n          loading={rules.loading}\n")
p.replace_once(W + "app/admin/franchises/page.tsx", "const { data, error, reload } = useLoad<Franchise[]>(", "const { data, error, loading, reload } = useLoad<Franchise[]>(")
p.replace_once(W + "app/admin/franchises/page.tsx", "empty=\"No franchises yet.\"", "empty=\"No franchises yet.\" loading={loading}")
p.replace_once(W + "app/admin/affiliates/page.tsx", "          empty=\"No affiliates yet.\"\n", "          empty=\"No affiliates yet.\"\n          loading={aff.loading || com.loading}\n")
p.replace_once(W + "app/admin/affiliates/page.tsx", "empty=\"No commissions yet.\"", "empty=\"No commissions yet.\" loading={com.loading}")
p.replace_once(W + "app/admin/categories/page.tsx", "const { data, error, reload } = useLoad<Category[]>(", "const { data, error, loading, reload } = useLoad<Category[]>(")
p.replace_once(W + "app/admin/categories/page.tsx", "          empty=\"No categories yet.\"\n", "          empty=\"No categories yet.\"\n          loading={loading}\n")

p.apply()
