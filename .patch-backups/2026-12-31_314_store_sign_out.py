"""Patch 314 - Kitchen / BackStore: after Sign out go to Sign in (it stayed on an empty Settings page).
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_314_store_sign_out.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('314_store_sign_out')
S = 'apps/store/app/settings.tsx'
p.superseded_if(S, 'router.dismissTo(', '315')
p.replace_once(S, "import { useRouter } from 'expo-router';", "import { Redirect, useRouter } from 'expo-router';")
p.replace_once(S, "  return (\n    <Screen scroll>", "  if (status === 'signed_out') return <Redirect href=\"/sign-in\" />;\n  return (\n    <Screen scroll>")
p.replace_once('readme.txt', "  2026-12-31  Fix: when the sign-in code could not be sent,", "  2026-12-31  Fix: Kitchen / BackStore goes to Sign in after Sign out; it stayed on an empty Settings page (patch 314).\n  2026-12-31  Fix: when the sign-in code could not be sent,")
p.apply()
