"""Helpers for the i18n patches: add catalog entries (key, English, Thai) and swap English literals for translation calls.
add() collects entries; finish() writes them into packages/i18n/src/messages/en.ts and th.ts (keys already present are skipped, so re-runs are safe)."""
import re
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch, ROOT

EN = "packages/i18n/src/messages/en.ts"
TH = "packages/i18n/src/messages/th.ts"


def q(text):
    return "'" + text.replace("\\", "\\\\").replace("'", "\\'") + "'"


class I18nPatch(Patch):
    def __init__(self, name):
        super().__init__(name)
        self.entries = []

    def add(self, key, en, th):
        self.entries.append((key, en, th))

    def replace_n(self, rel, old, new, n):
        """Replace `old` exactly n times (for text that legitimately appears more than once)."""
        path = ROOT / rel
        cur = self._current(path)
        if cur.count(new) >= 1 and cur.count(old) == 0:
            self.notes.append(f"skip (already applied): {rel}")
            return
        if cur.count(old) != n:
            self.abort(f"{rel}: expected {n} occurrences, found {cur.count(old)}:\n{old[:200]}")
        self._set(path, cur.replace(old, new))

    def import_i18n(self, rel, names):
        """Add `import { names } from '@lelelolo/i18n';` after the first line (an import) unless already there."""
        path = ROOT / rel
        cur = self._current(path)
        if "from '@lelelolo/i18n'" in cur:
            return
        lines = cur.split("\n")
        idx = next((i for i, ln in enumerate(lines) if ln.startswith("import ") and ln.rstrip().endswith(";")), None)
        lines.insert(0 if idx is None else idx + 1, f"import {{ {names} }} from '@lelelolo/i18n';")
        self._set(path, "\n".join(lines))

    def finish(self):
        en_cur = (ROOT / EN).read_text(encoding="utf-8")
        th_cur = (ROOT / TH).read_text(encoding="utf-8")
        en_lines, th_lines = [], []
        for key, en, th in self.entries:
            if f"'{key}':" in en_cur:
                continue
            en_lines.append(f"  {q(key)}: {q(en)},\n")
            th_lines.append(f"  {q(key)}: {q(th)},\n")
        if en_lines:
            self.replace_once(EN, "} as const;\n\nexport type TranslationKey", "".join(en_lines) + "} as const;\n\nexport type TranslationKey")
            self.replace_once(TH, "\n};\n", "\n" + "".join(th_lines) + "};\n")
        self.apply()
