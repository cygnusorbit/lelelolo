"""Patch 307 - readme.txt: the parts above the changelog are current again (migrations up to 0112, Edge Functions, new setup steps, Vendor wording).
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-30_307_readme_current.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch, ROOT

last = sorted((ROOT / 'supabase/migrations').glob('*.sql'))[-1].name[:4]
functions = ', '.join(sorted(d.name for d in (ROOT / 'supabase/functions').iterdir() if d.is_dir() and not d.name.startswith('_')))
p = Patch('307_readme_current')
R = 'readme.txt'
p.replace_once(R, 'Vendor/partner app, driver mode lives here later (Expo Router)', 'Vendor app, with Driver mode for the drivers of a Team (Expo Router)')
p.replace_once(R, 'SQL migrations, 0001 to 0108. 0002', f'SQL migrations, 0001 to {last}. 0002')
p.replace_once(R, 'Edge Functions (send-push, translate-messages, translate-app-wording, translate-text) and _shared helpers', f'Edge Functions ({functions}) and _shared helpers')
p.replace_once(R, 'in number order, 0001 to 0108 (0002', f'in number order, 0001 to {last} (0002')
p.replace_once(R, '  5. Idle providers are set offline', '  5. Idle vendors are set offline')
p.replace_once(R, '\n\nRULES\n', '''
  7. Currencies: on the website open Country settings, switch on the Currencies offered in each country and type each Exchange rate (only the US dollar has one at the start). In My franchise, Vendor rules, choose the default currency, the Delivery fee and what vendors may change.

RULES
''')
p.apply()
