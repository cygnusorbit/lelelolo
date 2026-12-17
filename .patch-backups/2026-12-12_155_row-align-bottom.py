"""A Row lined its children up by their middle, so a button next to labelled fields (label above the box) sat higher than the boxes.
Rows now line children up by their bottom edge, so the button's bottom matches the input boxes."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch
p = Patch("155_row-align-bottom")
p.replace_once("apps/web/src/components/ui.tsx", "display: 'flex', flexWrap: 'wrap', gap, alignItems: 'center' }}>{children}</div>;", "display: 'flex', flexWrap: 'wrap', gap, alignItems: 'flex-end' }}>{children}</div>;", done_if="gap, alignItems: 'flex-end'")
p.apply()
