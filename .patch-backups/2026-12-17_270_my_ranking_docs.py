"""Patch 270 (My ranking, phase 3): a types test and the docs (Names table, STATUS, checklist 96, changelog)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("270_my_ranking_docs")
p.create("packages/types/src/myRanking.test.ts", r"""import { describe, expect, it } from 'vitest';
import { MyRankingRowSchema, roundPoints } from './index';

const ranked = { ranked: true, score: 50, place: 2, of: 4, top_rated: false, pinned: false, sponsored: true, stars: 4, review_count: 0, reply_rate: 0, done: 0, cancelled: 0, completed_cap: 50,
  points: { stars: 40, replies: 0, finished_jobs: 0, cancellations: 0, new_vendor: 10 } };

describe('my ranking', () => {
  it('reads a ranked Vendor and a shop that is not ranked yet', () => {
    expect(MyRankingRowSchema.parse(ranked)).toMatchObject({ ranked: true, place: 2, of: 4, sponsored: true });
    expect(MyRankingRowSchema.parse({ ranked: false })).toEqual({ ranked: false });
  });
  it('reads numbers that arrive as text and refuses a broken answer', () => {
    expect(MyRankingRowSchema.parse({ ...ranked, score: '63.5', points: { ...ranked.points, stars: '40.0' } })).toMatchObject({ score: 63.5 });
    expect(MyRankingRowSchema.safeParse({ ...ranked, place: 'x' }).success).toBe(false);
    expect(MyRankingRowSchema.safeParse({ ranked: true }).success).toBe(false);
  });
  it('rounds points to one decimal', () => {
    expect(roundPoints(12.34)).toBe(12.3);
    expect(roundPoints(-6.66)).toBe(-6.7);
  });
});
""")
p.replace_once("docs/MASTER_PLAN.md", "| **Service badge** |", "| **My ranking** | Vendor app, Account menu (and a button on the Rating widget of Home): the Vendor's own score out of 100, place among Vendors of the same service in the same territory (\"Place 2 of 4\"), status (**Top rated**, **Pinned vendors**, **Sponsored**) and how many points each part gives: **Stars**, **Replies**, **Finished jobs**, **Cancellations**, **New Vendor bonus**. Only the Vendor's own numbers; the parts add up to the score the Recommended sort uses (migration 0076). A shop that is not approved and published sees \"not ranked yet\". Named 2026-12-17 (the user answered go) |\n| **Service badge** |")
p.replace_once("docs/STATUS.md", "Next step: Vendor score screen (name needed, 'My ranking' suggested).", "My ranking (patches 269-270, migration 0076 applied to TEST 2026-12-17): the Vendor app has a screen My ranking (Account menu, and a button on the Rating widget) showing the Vendor's own score, place, status and the points of Stars, Replies, Finished jobs, Cancellations and New Vendor bonus. Known gaps: on-time and acceptance rates are not in the score (plan line 277); nothing checked on a phone; Franchise staff have no view of a Vendor's parts. Next step: road route on the order page, then on-time and acceptance rates in the score, then a Sponsored Home row.")
p.replace_once("docs/TEST_CHECKLIST.md", "95. [ ] Home like Grab:", "96. [ ] My ranking (Vendor app, Thai dummy vendor or a real one): Account, My ranking opens a card with the score out of 100, Place N of M, and rows Stars, Replies, Finished jobs, Cancellations (red when below zero) and, for a new shop, New Vendor bonus. The points add up to the score (rounded). A new shop that is not approved sees the not-ranked message. Home: the Rating card has a My ranking button. Master pins or sponsors the shop on the website: the matching word shows on the card after a refresh. Thai text: no cut-off words.\n95. [ ] Home like Grab:")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-17  My ranking: a Vendor sees their own score, place, status and the points of each part of the score\n")
p.apply()
