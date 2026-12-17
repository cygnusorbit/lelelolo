"""Phase 29 review fix: the theme choices are <button> elements, which may only hold inline content. The preview used <div>s and the
name used an <h3> inside the button (not valid HTML; some screen readers read it badly). Now spans with the same look."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("144_theme-page-valid-html")
p.superseded_if('apps/web/src/app/settings/theme/page.tsx', 'ColourRow', "146")
F = "apps/web/src/app/settings/theme/page.tsx"
p.replace_once(F,
"""    <div aria-hidden style={{ background: v['--lx-page'], padding: spacing.md, borderRadius: v['--lx-card-radius'], border: `${sizes.borderThin}px solid ${colors.border}`, fontFamily: v['--lx-font'] }}>
      <div style={{ background: v['--lx-card'], border: v['--lx-card-border'], boxShadow: v['--lx-card-shadow'], borderRadius: v['--lx-card-radius'], padding: spacing.md, display: 'flex', flexDirection: 'column', gap: spacing.sm }}>""",
"""    <span aria-hidden style={{ display: 'block', background: v['--lx-page'], padding: spacing.md, borderRadius: v['--lx-card-radius'], border: `${sizes.borderThin}px solid ${colors.border}`, fontFamily: v['--lx-font'] }}>
      <span style={{ background: v['--lx-card'], border: v['--lx-card-border'], boxShadow: v['--lx-card-shadow'], borderRadius: v['--lx-card-radius'], padding: spacing.md, display: 'flex', flexDirection: 'column', gap: spacing.sm }}>""")
p.replace_once(F,
"""        <span style={{ ...textStyles.label, fontFamily: 'inherit', alignSelf: 'flex-start', background: colors.primary, color: colors.primaryText, borderRadius: v['--lx-control-radius'], padding: `${spacing.xs}px ${spacing.md}px` }}>Button</span>
      </div>
    </div>""",
"""        <span style={{ ...textStyles.label, fontFamily: 'inherit', alignSelf: 'flex-start', background: colors.primary, color: colors.primaryText, borderRadius: v['--lx-control-radius'], padding: `${spacing.xs}px ${spacing.md}px` }}>Button</span>
      </span>
    </span>""")
p.replace_once(F,
"""                <H3>{WEB_THEME_SPEC[k].label}{k === DEFAULT_WEB_THEME ? ' (default)' : ''}</H3>""",
"""                <span style={{ ...textStyles.h3 }}>{WEB_THEME_SPEC[k].label}{k === DEFAULT_WEB_THEME ? ' (default)' : ''}</span>""")
p.replace_once(F,
"""import { Button, Card, Caption, H2, H3, Muted, Notice, Row } from '../../../components/ui';""",
"""import { Button, Card, Caption, H2, Muted, Notice, Row } from '../../../components/ui';""")
p.apply()
