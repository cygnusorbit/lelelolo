"""Patch 289 - fix a stale test left by patch 285: the invitation view now carries its page texts (migration 0107, step 5e-5).
The test now checks the real behaviour (English fallback texts when the database sends none; a text the database sends wins), not a weaker check.
Followed: packages/types/src/campaign.ts (inviteEnglishTexts, toInviteView).
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-28_289_fix_invite_view_test.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch('289_fix_invite_view_test')
T = 'packages/supabase/src/campaigns.test.ts'
p.replace_once(T,
 "import { createCampaignApi } from './campaigns';\n",
 "import { inviteEnglishTexts } from '@lelelolo/types';\nimport { createCampaignApi } from './campaigns';\n")
p.replace_once(T,
 "    expect(await rpcClient([{ data: { valid: true, language: 'th', brand: 'Home Pros', opted_out: false } }]).api.openInvite('t')).toEqual({ ok: true, data: { valid: true, language: 'th', brand: 'Home Pros', optedOut: false } });\n",
 "    expect(await rpcClient([{ data: { valid: true, language: 'th', brand: 'Home Pros', opted_out: false } }]).api.openInvite('t')).toEqual({ ok: true, data: { valid: true, language: 'th', brand: 'Home Pros', optedOut: false, texts: inviteEnglishTexts('Home Pros') } });\n"
 "    const sentTexts = await rpcClient([{ data: { valid: true, language: 'th', brand: 'Home Pros', opted_out: false, texts: { stop_button: 'หยุดรับข้อความ' } } }]).api.openInvite('t');\n"
 "    expect(sentTexts.ok && sentTexts.data.texts.stop_button).toBe('หยุดรับข้อความ');\n"
 "    expect(sentTexts.ok && sentTexts.data.texts.open_app).toBe(inviteEnglishTexts('Home Pros').open_app);\n")
p.apply()
