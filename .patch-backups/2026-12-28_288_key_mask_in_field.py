"""Patch 288 - Translation service: a saved key shows INSIDE the key box as bullets plus its last 4 letters (the standard pattern: WordPress core, Simpplr, Firefox logins).
Click into the box and it clears for a new key; leave it alone and the saved key stays. The mask is never sent as a key (Save key stays off until something is typed).
Replaces patches 286-287 (grey placeholder, green line). The label is 'Key' again (the unconfirmed name 'New key' is gone).
Followed: Names table row 75 (Key set + last 4 letters stay in the card's badge); existing Field component (apps/web/src/components/ui.tsx), no change to it.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-28_288_key_mask_in_field.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch('288_key_mask_in_field')
F = 'apps/web/src/components/TranslationServiceManager.tsx'
p.replace_once(F,
 "  const [keys, setKeys] = useState<Record<string, string>>({});\n",
 "  const [keys, setKeys] = useState<Record<string, string>>({});\n  const [editing, setEditing] = useState<Record<string, boolean>>({});\n")
p.replace_once(F,
 "    if (saved) setKeys((k) => ({ ...k, [r.service]: '' }));",
 "    if (saved) { setKeys((k) => ({ ...k, [r.service]: '' })); setEditing((e) => ({ ...e, [r.service]: false })); }")
p.replace_once(F,
 """              {r.keySet ? <Notice kind="ok">{`Key set ••••••••••••${r.keyLast4 ?? ''}`}</Notice> : null}
              <Field label={r.keySet ? 'New key' : 'Key'} type="password" value={keys[r.service] ?? ''} onChange={(v) => setKeys((k) => ({ ...k, [r.service]: v }))} maxLength={255} />""",
 """              <div
                style={{ display: 'flex', flexDirection: 'column' }}
                onFocus={() => { if (r.keySet) setEditing((e) => ({ ...e, [r.service]: true })); }}
                onBlur={() => { if ((keys[r.service] ?? '').trim() === '') setEditing((e) => ({ ...e, [r.service]: false })); }}
              >
                <Field
                  label="Key"
                  type={r.keySet && !editing[r.service] ? 'text' : 'password'}
                  value={r.keySet && !editing[r.service] ? `${'•'.repeat(12)}${r.keyLast4 ?? ''}` : (keys[r.service] ?? '')}
                  onChange={(v) => setKeys((k) => ({ ...k, [r.service]: v }))}
                  maxLength={255}
                />
              </div>""")
R = 'readme.txt'
p.replace_once(R,
 'a saved key now shows as a visible line "Key set ............last 4 letters" above the key box (patches 286-287, apps/web TranslationServiceManager).',
 'a saved key now shows inside the key box as bullets plus its last 4 letters; click the box to type a new key (patches 286-288, apps/web TranslationServiceManager).')
p.apply()
