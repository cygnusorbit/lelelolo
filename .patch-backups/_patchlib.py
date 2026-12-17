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

    def replace_once(self, rel, old, new, done_if=None):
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
        if cur.count(new) >= 1 and (n == 0 or old in new):
            self.notes.append(f"skip (already applied): {rel}")
            return
        if n != 1:
            self.abort(f"{rel}: target text found {n} times (need exactly 1):\n---\n{old[:300]}\n---")
        self._set(p, cur.replace(old, new, 1))

    def superseded_if(self, rel, marker, by):
        """Stop quietly (exit 0, nothing written) when a later patch has already replaced the text this patch edits. Marker: text that exists only after the later patch."""
        p = ROOT / rel
        if p.exists() and marker in p.read_text(encoding="utf-8"):
            print(f"Nothing to do: patch already applied, and later replaced by patch {by} ({rel}).")
            sys.exit(0)

    def replace_n(self, rel, old, new, n, done_if=None):
        """Like replace_once, but the old text must occur exactly n times; all n are replaced."""
        p = ROOT / rel
        if not p.exists():
            self.abort(f"{rel} not found")
        cur = self._current(p)
        if done_if is not None and done_if in cur:
            self.notes.append(f"skip (already applied, found {done_if.strip()[:40]!r}): {rel}")
            return
        c = cur.count(old)
        if c == 0 and cur.count(new) >= n:
            self.notes.append(f"skip (already applied): {rel}")
            return
        if c != n:
            self.abort(f"{rel}: target text found {c} times (need exactly {n}):\n---\n{old[:300]}\n---")
        self._set(p, cur.replace(old, new))

    def rewrite(self, rel, new_text, old_sha1, done_if=None):
        """Replace a whole file. Allowed only when the file is exactly the version this patch was written for (sha1), or already the new text."""
        import hashlib
        p = ROOT / rel
        if not p.exists():
            self.abort(f"{rel} not found")
        cur = self._current(p)
        if cur == new_text or (done_if is not None and done_if in cur):
            self.notes.append(f"skip (already applied): {rel}")
            return
        if hashlib.sha1(cur.encode("utf-8")).hexdigest() != old_sha1:
            self.abort(f"{rel} is not the version this patch was written for (someone changed it); refusing to overwrite")
        self._set(p, new_text)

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
