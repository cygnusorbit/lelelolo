"""Root cause of the duplicate Tabs (2026-12-12): replace_once() decides "already applied" only when the exact new text is still in the
file. When a later patch changes part of an inserted block, a re-run no longer sees it and inserts it a second time.
Fix: replace_once() takes an optional done_if marker (text that exists only once the edit has been made); if the marker is there,
the edit is skipped. Patch 134 now passes markers for its two insertions. Old patches keep working (the argument is optional)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("138_patchlib-done-if")
B = ".patch-backups/"
p.replace_once(B + "_patchlib.py",
'''    def replace_once(self, rel, old, new):
        p = ROOT / rel
        if not p.exists():
            self.abort(f"{rel} not found")
        cur = self._current(p)
        n = cur.count(old)
        if cur.count(new) >= 1 and (n == 0 or old in new):''',
'''    def replace_once(self, rel, old, new, done_if=None):
        """done_if: text that is in the file only after this edit (for example the name of something the edit adds). Use it for
        insertions whose code a later patch may change, so a re-run does not insert it again."""
        p = ROOT / rel
        if not p.exists():
            self.abort(f"{rel} not found")
        cur = self._current(p)
        if done_if is not None and done_if in cur:
            self.notes.append(f"skip (already applied, found {done_if.strip()[:40]!r}): {rel}")
            return
        n = cur.count(old)
        if cur.count(new) >= 1 and (n == 0 or old in new):''')
p.replace_once(B + "2026-12-12_134_appearance-tabs.py",
'''import { useEffect, useId, useRef, useState } from 'react';
import type { CSSProperties, KeyboardEvent, ReactNode } from 'react';
""")''',
'''import { useEffect, useId, useRef, useState } from 'react';
import type { CSSProperties, KeyboardEvent, ReactNode } from 'react';
""", done_if="import { useEffect, useId, useRef, useState } from 'react';")''')
p.replace_once(B + "2026-12-12_134_appearance-tabs.py",
'''
export const Notice = ({ kind, children }""")
''',
'''
export const Notice = ({ kind, children }""", done_if="export const Tabs = ")
''')
p.apply()
