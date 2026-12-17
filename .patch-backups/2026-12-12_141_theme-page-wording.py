"""Phase 29D fix: the Theme page said "Saved for you" under the default theme when the person had not saved anything.
Now: "Saved for you" only under a theme that is really saved; the default says "In use (nothing saved yet)" when nothing is saved."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("141_theme-page-wording")
p.replace_once("apps/web/src/app/settings/theme/page.tsx",
"""                {k === current && !saved.loading ? <Caption>Saved for you</Caption> : null}""",
"""                {saved.loading || saved.error ? null : k === savedKey ? <Caption>Saved for you</Caption> : savedKey === null && k === DEFAULT_WEB_THEME ? <Caption>In use (nothing saved yet)</Caption> : null}""")
p.apply()
