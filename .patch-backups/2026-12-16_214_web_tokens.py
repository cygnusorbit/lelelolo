"""Patch 214: the website uses spacing, radius and size tokens instead of literal numbers (MASTER_PLAN section 16, rule 16).
Skipped on purpose: minWidth 120 to 260 on table columns and fields (ui.tsx, affiliates, categories, CategoryManager, theme): a token would change how wide those columns are."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("214_web_tokens")
W = "apps/web/src/"
p.replace_once("packages/tokens/src/index.ts", "  avatarSmall: 64, cardPhoto: 96, promoCard: 132, sosButton: 128,\n",
  "  avatarSmall: 64, cardPhoto: 96, promoCard: 132, sosButton: 128,\n  /** Widest a website page or dialog grows: sign-in form, narrow page, wide page, dialog. */\n  pageForm: 420, pageNarrow: 560, pageWide: 760, pageDialog: 820,\n")
# gaps
p.replace_once(W+"app/admin/affiliates/page.tsx", "flexDirection: 'column', gap: 8 }}>", "flexDirection: 'column', gap: spacing.sm }}>")
p.replace_once(W+"app/admin/affiliates/page.tsx", "import { bahtToMinor, formatBaht } from '@lelelolo/types';", "import { spacing } from '@lelelolo/tokens';\nimport { bahtToMinor, formatBaht } from '@lelelolo/types';")
p.replace_once(W+"components/UnpaidFranchisesCard.tsx", "flexDirection: 'column', gap: 8 }}>", "flexDirection: 'column', gap: spacing.sm }}>")
p.replace_once(W+"components/UnpaidFranchisesCard.tsx", "import { UnpaidFranchisesSchema,", "import { spacing } from '@lelelolo/tokens';\nimport { UnpaidFranchisesSchema,")
p.replace_once(W+"app/admin/categories/page.tsx", "alignItems: 'center', gap: 8 }}><IonIcon name={c.icon", "alignItems: 'center', gap: spacing.sm }}><IonIcon name={c.icon")
p.replace_once(W+"app/admin/categories/page.tsx", "alignItems: 'center', gap: 12 }}><IonIcon name={iconCategory", "alignItems: 'center', gap: spacing.md }}><IonIcon name={iconCategory")
p.replace_once(W+"app/admin/categories/page.tsx", "import { useEffect, useState } from 'react';", "import { useEffect, useState } from 'react';\nimport { spacing } from '@lelelolo/tokens';")
# radius and logo
p.replace_once(W+"components/Campaigns.tsx", "borderRadius: 8", "borderRadius: radius.md")
p.replace_once(W+"components/Campaigns.tsx", "import { colors, sizes, spacing, textStyles } from '@lelelolo/tokens';", "import { colors, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';")
p.replace_once(W+"app/shop/[id]/page.tsx", "style={{ width: 64, height: 64, objectFit", "style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, objectFit")
p.replace_once(W+"app/shop/[id]/page.tsx", "import { radius, spacing, fontWeights } from '@lelelolo/tokens';", "import { radius, sizes, spacing, fontWeights } from '@lelelolo/tokens';")
# page widths
p.replace_once(W+"app/a/[code]/page.tsx", "maxWidth: 560, margin", "maxWidth: sizes.pageNarrow, margin")
p.replace_once(W+"app/a/[code]/page.tsx", "import { colors, spacing, textStyles } from '@lelelolo/tokens';", "import { colors, sizes, spacing, textStyles } from '@lelelolo/tokens';")
p.replace_once(W+"app/affiliate/page.tsx", "maxWidth: 760, margin", "maxWidth: sizes.pageWide, margin")
p.replace_once(W+"app/page.tsx", "maxWidth: 560 }}>", "maxWidth: sizes.pageNarrow }}>")
p.replace_once(W+"app/page.tsx", "import { spacing } from '@lelelolo/tokens';", "import { sizes, spacing } from '@lelelolo/tokens';")
p.replace_once(W+"app/login/page.tsx", "maxWidth: 420, margin", "maxWidth: sizes.pageForm, margin")
p.replace_once(W+"app/login/page.tsx", "import { spacing } from '@lelelolo/tokens';", "import { sizes, spacing } from '@lelelolo/tokens';")
p.replace_once(W+"components/LegalPage.tsx", "maxWidth: 760, margin", "maxWidth: sizes.pageWide, margin")
p.replace_once(W+"components/LegalPage.tsx", "import { colors, spacing, textStyles } from '@lelelolo/tokens';", "import { colors, sizes, spacing, textStyles } from '@lelelolo/tokens';")
p.replace_once(W+"components/Modal.tsx", "maxWidth: 820,", "maxWidth: sizes.pageDialog,")
p.replace_once(W+"components/Shell.tsx", "return <main style={{ padding: spacing.xl, maxWidth: 560 }}><Card><H1>Not connected", "return <main style={{ padding: spacing.xl, maxWidth: sizes.pageNarrow }}><Card><H1>Not connected")
p.replace_once(W+"components/Shell.tsx", "\n      <main style={{ padding: spacing.xl, maxWidth: 560 }}>", "\n      <main style={{ padding: spacing.xl, maxWidth: sizes.pageNarrow }}>")
p.replace_once(W+"components/Shell.tsx", "import { colors, minHitArea, spacing, textStyles } from '@lelelolo/tokens';", "import { colors, minHitArea, sizes, spacing, textStyles } from '@lelelolo/tokens';")
p.apply()
