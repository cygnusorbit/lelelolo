"""Shared safety helpers for lelelolo patches (rules 1, 5, 11).
- ROOT defaults to ~/Desktop/lelelolo; override with LELELOLO_ROOT.
- create(): writes a new file; if it exists with identical text it is skipped; if different, ABORT (never overwrites silently).
- replace_once(): the old text must occur EXACTLY once, else ABORT. If the new text is already present and the old is gone, it is skipped (re-run safe).
- Every file is backed up to .patch-backups/_originals/<patch>-<timestamp>/ before it is changed.
- Nothing is written until every edit has been checked (all-or-nothing)."""
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(os.environ.get("LELELOLO_ROOT", Path.home() / "Desktop" / "lelelolo")).resolve()


class Patch:
    def __init__(self, name):
        self.name = name
        self.bk = ROOT / ".patch-backups" / "_originals" / f"{name}-{time.strftime('%Y%m%d-%H%M%S')}"
        self.plan = []  # (kind, path, payload)
        self.notes = []
        if not (ROOT / "package.json").exists():
            sys.exit(f"ABORT: {ROOT} does not look like the lelelolo repo (no package.json). Set LELELOLO_ROOT.")

    def abort(self, msg):
        sys.exit(f"ABORT (nothing was written): {msg}")

    def create(self, rel, text):
        p = ROOT / rel
        if p.exists():
            if p.read_text(encoding="utf-8") == text:
                self.notes.append(f"skip (already identical): {rel}")
                return
            self.abort(f"{rel} already exists with different content; refusing to overwrite")
        self.plan.append(("create", p, text))

    def replace_once(self, rel, old, new):
        p = ROOT / rel
        if not p.exists():
            self.abort(f"{rel} not found")
        cur = self._current(p)
        n = cur.count(old)
        if cur.count(new) >= 1 and (n == 0 or old in new):
            self.notes.append(f"skip (already applied): {rel}")
            return
        if n != 1:
            self.abort(f"{rel}: target text found {n} times (need exactly 1):\n---\n{old[:300]}\n---")
        self._set(p, cur.replace(old, new, 1))

    def _current(self, p):
        for kind, path, payload in reversed(self.plan):
            if path == p:
                return payload
        return p.read_text(encoding="utf-8")

    def _set(self, p, text):
        self.plan = [(k, pp, t) for (k, pp, t) in self.plan if pp != p or k == "create"]
        for i, (k, pp, t) in enumerate(self.plan):
            if pp == p and k == "create":
                self.plan[i] = ("create", p, text)
                return
        self.plan.append(("edit", p, text))

    def apply(self):
        if not self.plan:
            print("Nothing to do: patch already applied.")
            for n in self.notes:
                print("  " + n)
            return
        for kind, p, text in self.plan:
            p.parent.mkdir(parents=True, exist_ok=True)
            if kind == "edit":
                dest = self.bk / p.relative_to(ROOT)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, dest)
            p.write_text(text, encoding="utf-8")
            print(f"{'created' if kind == 'create' else 'edited '} {p.relative_to(ROOT)}")
        for n in self.notes:
            print("  " + n)
        print(f"OK: {self.name} applied ({len(self.plan)} files). Backups of edited files: {self.bk}")
