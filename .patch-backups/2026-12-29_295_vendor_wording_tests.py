"""Patch 295 - tests follow migration 0109 (English message texts say Vendor, not provider).
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-29_295_vendor_wording_tests.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch('295_vendor_wording_tests')
D = 'packages/db-tests/src/'
p.replace_once(D + 'messageSeed.test.ts', "title: 'A new provider opened near Home'", "title: 'A new Vendor opened near Home'")
p.replace_once(D + 'alerts.test.ts', "title: 'A new provider opened near Home'", "title: 'A new Vendor opened near Home'")
p.replace_once(D + 'phase8.test.ts', "['Order accepted', 'Your provider has arrived', 'Your provider is on the way']", "['Order accepted', 'Your Vendor has arrived', 'Your Vendor is on the way']")
p.replace_once(D + 'dispatch.test.ts', "expect(await titles(ID.custA)).toContain('Your provider may be late');", "expect(await titles(ID.custA)).toContain('Your Vendor may be late');")
p.replace_once(D + 'dispatch.test.ts', "t === 'Your provider may be late'", "t === 'Your Vendor may be late'")
p.replace_once(D + 'unpaidFranchise.test.ts', "notices('Approving new providers is paused')", "notices('Approving new Vendors is paused')")
p.replace_once(D + 'harness.ts', "  await db.exec(migration('0108_translation_services.sql'));\n", "  await db.exec(migration('0108_translation_services.sql'));\n  await db.exec(migration('0109_vendor_wording_messages.sql'));\n")
p.apply()
