"""Phase 29E fix: tabs that are not picked used the fixed Cards colour; they now use the theme's card colour, so in Sash they are white
on the grey page like every other box. Found by the page check in Sash (Appearance)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("142_tabs-theme-bg")
p.superseded_if('apps/web/src/components/ui.tsx', 'color: on ? colors.primaryInk : themeVar.muted', "146")
p.replace_once("apps/web/src/components/ui.tsx",
"""background: on ? colors.primarySoft : colors.surface, color: on ? colors.primaryInk : colors.textMuted,""",
"""background: on ? colors.primarySoft : themeVar.card, color: on ? colors.primaryInk : colors.textMuted,""")
p.apply()
