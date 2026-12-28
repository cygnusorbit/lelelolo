"""Patch 287 - Translation service: while a key is saved, a visible line "Key set ............1234" shows above the key box (replaces the grey placeholder of patch 286).
Followed: Names table row 75 (Key set + last 4 letters); existing Notice component (apps/web/src/components/ui.tsx), no new component, no new name.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-28_287_key_set_line.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch('287_key_set_line')
F = 'apps/web/src/components/TranslationServiceManager.tsx'
p.replace_once(F,
 """              <Field label={r.keySet ? 'New key' : 'Key'} type="password" value={keys[r.service] ?? ''} onChange={(v) => setKeys((k) => ({ ...k, [r.service]: v }))} maxLength={255} placeholder={r.keySet ? `Key set …${r.keyLast4 ?? ''}` : undefined} />""",
 """              {r.keySet ? <Notice kind="ok">{`Key set ••••••••••••${r.keyLast4 ?? ''}`}</Notice> : null}
              <Field label={r.keySet ? 'New key' : 'Key'} type="password" value={keys[r.service] ?? ''} onChange={(v) => setKeys((k) => ({ ...k, [r.service]: v }))} maxLength={255} />""")
R = 'readme.txt'
p.replace_once(R,
 'the key box now shows "Key set ...last 4 letters" while a key is saved (patch 286, apps/web TranslationServiceManager).',
 'a saved key now shows as a visible line "Key set ............last 4 letters" above the key box (patches 286-287, apps/web TranslationServiceManager).')
p.apply()
