"""Patch 286 - Translation service: the key box shows "Key set ...last4" inside the box while a key is saved (it was empty).
Followed: Names table row 75 (Key set + last 4 letters); existing Field `placeholder` prop (apps/web/src/components/ui.tsx), no new component.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-28_286_key_last4_in_field.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch('286_key_last4_in_field')
F = 'apps/web/src/components/TranslationServiceManager.tsx'
p.replace_once(F,
 """<Field label={r.keySet ? 'New key' : 'Key'} type="password" value={keys[r.service] ?? ''} onChange={(v) => setKeys((k) => ({ ...k, [r.service]: v }))} maxLength={255} />""",
 """<Field label={r.keySet ? 'New key' : 'Key'} type="password" value={keys[r.service] ?? ''} onChange={(v) => setKeys((k) => ({ ...k, [r.service]: v }))} maxLength={255} placeholder={r.keySet ? `Key set …${r.keyLast4 ?? ''}` : undefined} />""")
p.apply()
