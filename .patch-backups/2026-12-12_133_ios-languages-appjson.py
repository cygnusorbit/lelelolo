"""Patch 133: both apps declare English and Thai to iPhone (CFBundleLocalizations), so Settings > app > Language lists them. Run: cd ~/Desktop/lelelolo && python3 .patch-backups/2026-12-12_133_ios-languages-appjson.py"""
import os, shutil, sys, time
root = os.environ.get('LELELOLO_ROOT', os.path.expanduser('~/Desktop/lelelolo'))
BLOCK = '      "infoPlist": {\n        "CFBundleDevelopmentRegion": "en",\n        "CFBundleLocalizations": ["en", "th"]\n      }\n    },'
for app in ('customer', 'vendor'):
    path = os.path.join(root, 'apps', app, 'app.json')
    old = '    "ios": {\n      "bundleIdentifier": "com.lelelolo.%s"\n    },' % app
    new = '    "ios": {\n      "bundleIdentifier": "com.lelelolo.%s",\n%s' % (app, BLOCK)
    text = open(path, encoding='utf-8').read()
    if 'CFBundleLocalizations' in text:
        print('skip (already applied):', path); continue
    if text.count(old) != 1:
        sys.exit('ABORT: target text not found exactly once in ' + path)
    bdir = os.path.join(root, '.patch-backups', '_originals', 'ios-languages-' + time.strftime('%Y%m%d-%H%M%S'))
    os.makedirs(bdir, exist_ok=True)
    shutil.copy2(path, os.path.join(bdir, app + '-app.json'))
    open(path, 'w', encoding='utf-8').write(text.replace(old, new))
    print('edited', path)
print('OK: patch 133 applied')
