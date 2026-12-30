"""Patch 294 - .gitignore: ignore supabase/.temp/ (the Supabase CLI's own link files, made on every machine).
After it, run once:  cd ~/Desktop/lelelolo && git rm -r --cached supabase/.temp   (stops tracking the two files, keeps them on disk)
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-29_294_gitignore_supabase_temp.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch('294_gitignore_supabase_temp')
p.replace_once('.gitignore', "apps/*/android/\n", "apps/*/android/\nsupabase/.temp/\n")
p.apply()
