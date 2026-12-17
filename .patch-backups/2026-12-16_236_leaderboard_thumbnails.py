"""Patch 236: shop thumbnails on the Leaderboard (client-side join to vendors.photo_path, no migration)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("236_leaderboard_thumbnails")
p.replace_once("packages/types/src/rewardView.ts", "export type LeaderRow = z.infer<typeof LeaderRowSchema>;", "export type LeaderRow = z.infer<typeof LeaderRowSchema>;\n/** A Leaderboard row with the shop's thumbnail path (vendors.photo_path), null when the vendor has no photo. */\nexport type LeaderEntry = LeaderRow & { photoPath: string | null };")
R = "packages/supabase/src/rewards.ts"
p.replace_once(R, "type HandymanInviteView, type LeaderRow, type Member,", "type HandymanInviteView, type LeaderEntry, type Member,")
p.replace_once(R, "    async leaderboard(categoryId: string | null, franchiseId: string | null, limit = 10): Promise<ApiResult<LeaderRow[]>> {", "    async leaderboard(categoryId: string | null, franchiseId: string | null, limit = 10): Promise<ApiResult<LeaderEntry[]>> {")
p.replace_once(R, """      const parsed = z.array(LeaderRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    /** The territory""", """      const parsed = z.array(LeaderRowSchema).safeParse(data);
      if (!parsed.success) return unexpected();
      // Thumbnails: one extra read of the shops' photo paths. If it fails the list still shows, without pictures.
      const photos = new Map<string, string | null>();
      if (parsed.data.length > 0) {
        const { data: shops } = await client.from('vendors').select('id, photo_path').in('id', parsed.data.map((r) => r.vendor_id));
        const shopRows = z.array(z.object({ id: z.string(), photo_path: z.string().nullable() })).safeParse(shops);
        if (shopRows.success) shopRows.data.forEach((s) => photos.set(s.id, s.photo_path));
      }
      return ok(parsed.data.map((r) => ({ ...r, photoPath: photos.get(r.vendor_id) ?? null })));
    },
    /** The territory""")
S = "apps/customer/app/leaderboard.tsx"
p.replace_once(S, "import type { LeaderRow } from '@lelelolo/types';", "import type { LeaderEntry } from '@lelelolo/types';")
p.replace_once(S, "import { Pressable, Text, View } from 'react-native';", "import { Image, Pressable, Text, View } from 'react-native';")
p.replace_once(S, "import { colors, nativeText, spacing } from '@lelelolo/tokens';", "import { colors, nativeText, radius, sizes, spacing } from '@lelelolo/tokens';")
p.replace_once(S, "useState<LeaderRow[] | null>(null);", "useState<LeaderEntry[] | null>(null);")
p.replace_once(S, "              <Text style={{ ...nativeText.h1, color: colors.primaryInk }}>{row.place}</Text>\n", """              <Text style={{ ...nativeText.h1, color: colors.primaryInk }}>{row.place}</Text>
              {row.photoPath && apis ? (
                <Image accessibilityIgnoresInvertColors source={{ uri: apis.shop.publicPhotoUrl(row.photoPath) }} style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill, backgroundColor: colors.border }} />
              ) : (
                <View style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill, backgroundColor: colors.border, alignItems: 'center', justifyContent: 'center' }}>
                  <Text style={{ ...nativeText.h2 }}>{row.shop_name.trim().charAt(0).toUpperCase()}</Text>
                </View>
              )}
""")
p.replace_once("docs/STATUS.md", "Leaderboard screen (patch 235, no migration):", "Leaderboard screen (patches 235 and 236, no migration; each row shows the shop's photo, or its first letter when there is none):")
p.replace_once("docs/TEST_CHECKLIST.md", "85. [ ] Customer app, Account, Leaderboard: the list shows places 1 to 10 with stars and review count;", "85. [ ] Customer app, Account, Leaderboard: the list shows places 1 to 10 with the shop photo (or its first letter), stars and review count;")
p.replace_once("readme.txt", "  2026-12-16  Leaderboard screen in the customer app: best-rated vendors by service, with a My territory switch", "  2026-12-16  Leaderboard shop thumbnails: each row shows the shop's photo or its first letter\n  2026-12-16  Leaderboard screen in the customer app: best-rated vendors by service, with a My territory switch")
p.apply()
