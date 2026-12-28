"""Patch 290 - db-tests: set a test timeout that fits an in-process database (the 5 s default is for unit tests).
Cause: on the user's Mac the full run (npm test) timed out two heavy dispatch tests (15 s and 18 s under load; 7 s alone). No assertion is changed.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-28_290_db_test_timeouts.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch('290_db_test_timeouts')
p.create('packages/db-tests/vitest.config.ts',
"""import { defineConfig } from 'vitest/config';

// These tests build a whole database in memory (every migration), so one test can take several seconds, and far longer on a busy computer.
// The default 5 s limit is meant for small unit tests. What a test checks is unchanged.
export default defineConfig({ test: { testTimeout: 60_000, hookTimeout: 120_000 } });
""")
head = '== Unreleased (goes into the next major push) =='
p.replace_once('readme.txt', head + '\n', head + '\n  2026-12-28  Database tests: a 60 s test limit for packages/db-tests (the 5 s default timed out two heavy dispatch tests on a busy computer; patch 290).\n')
p.apply()
