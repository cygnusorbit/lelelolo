"""Patch 218: the Master uploads a picture per category (migration 0061); the customer apps draw it in the service grid instead of the built-in icon."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("218_category_pictures")
# types + discovery
p.replace_once("packages/types/src/seed.ts", "export type CategoryInfo = { id: string; name: string; instant?: boolean; icon?: string | null };", "export type CategoryInfo = { id: string; name: string; instant?: boolean; icon?: string | null; /** Picture uploaded by the Master; drawn instead of the icon. */ iconPath?: string | null };")
p.replace_once("packages/discovery/src/rows.ts", "icon: z.string().nullish() });", "icon: z.string().nullish(), icon_path: z.string().nullish() });")
U = "apps/customer/src/data/useCatalog.ts"
p.replace_once(U, "client.from('categories').select('id, name, icon').order('sort_order')", "client.from('categories').select('id, name, icon, icon_path').order('sort_order')")
p.replace_once(U, "categories: cats.data });", "categories: cats.data.map((c) => ({ id: c.id, name: c.name, icon: c.icon ?? null, iconPath: c.icon_path ?? null })) });")
# supabase api
p.replace_once("packages/supabase/src/shop.ts", "  publicPhotoUrl(path: string): string {", "  /** The picture the Master uploaded for a category. */\n  categoryIconUrl(path: string): string {\n    return client.storage.from('category-icons').getPublicUrl(path).data.publicUrl;\n  },\n\n  publicPhotoUrl(path: string): string {")
# ui tile
H = "packages/ui/src/HomeViews.tsx"
p.replace_once(H, "export const ServiceTile = ({ icon, label, onPress, width }: { icon: IconName; label: string; onPress: () => void; width?: number }) => (", "export const ServiceTile = ({ icon, label, onPress, width, imageUrl }: { icon: IconName; label: string; onPress: () => void; width?: number; imageUrl?: string | null }) => (")
p.replace_once(H, "      <AppIcon name={icon} size={sizes.serviceIcon} color={colors.primaryInk} />\n    </View>\n    <Text numberOfLines={3}", "      {imageUrl ? <Image accessibilityIgnoresInvertColors source={{ uri: imageUrl }} style={{ width: sizes.serviceIcon, height: sizes.serviceIcon }} resizeMode=\"contain\" /> : <AppIcon name={icon} size={sizes.serviceIcon} color={colors.primaryInk} />}\n    </View>\n    <Text numberOfLines={3}")
# customer home + search
W = "apps/customer/src/home/CustomerWidgets.tsx"
p.replace_once(W, "photoUrl: (path: string) => string | null; progress:", "photoUrl: (path: string) => string | null; iconUrl: (path: string) => string | null; progress:")
p.replace_once(W, "    photoUrl: (path) => (apis ? apis.shop.publicPhotoUrl(path) : null),\n", "    photoUrl: (path) => (apis ? apis.shop.publicPhotoUrl(path) : null),\n    iconUrl: (path) => (apis ? apis.shop.categoryIconUrl(path) : null),\n")
p.replace_once(W, "<ServiceTile key={c.id} icon={categoryIcon(c.name, c.icon)} label={c.name}", "<ServiceTile key={c.id} icon={categoryIcon(c.name, c.icon)} imageUrl={c.iconPath ? data.iconUrl(c.iconPath) : null} label={c.name}")
S = "apps/customer/app/search.tsx"
p.replace_once(S, "import { useLookAround } from '../src/state/useLookAround';", "import { useLookAround } from '../src/state/useLookAround';\nimport { useApis } from '../src/state/session';")
p.replace_once(S, "  const { categories, vendors } = useCatalog();", "  const { categories, vendors } = useCatalog();\n  const apis = useApis();")
p.replace_once(S, "<ServiceTile key={c.id} width={SERVICE_WIDTH} icon={categoryIcon(c.name, c.icon)} label={c.name}", "<ServiceTile key={c.id} width={SERVICE_WIDTH} icon={categoryIcon(c.name, c.icon)} imageUrl={c.iconPath && apis ? apis.shop.categoryIconUrl(c.iconPath) : null} label={c.name}")
# website
A = "apps/web/src/app/admin/categories/page.tsx"
p.replace_once(A, "icon: string | null; group_id: string;", "icon: string | null; icon_path: string | null; group_id: string;")
p.replace_once(A, ".select('id, group_name, name, icon, group_id,", ".select('id, group_name, name, icon, icon_path, group_id,")
p.replace_once(A, "  useEffect(() => {\n    setDocs(",
"""  const pictureTypes: Readonly<Record<string, string>> = { 'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp' };
  const uploadPicture = (file: File | undefined) => {
    if (!client || !iconCategory || !file) return;
    const ext = pictureTypes[file.type];
    if (!ext) { setProblem('Use a PNG, JPG or WebP picture.'); return; }
    if (file.size > 500_000) { setProblem('The picture is too large. Keep it under 500 KB.'); return; }
    setProblem(null);
    const path = `${iconCategory.id}/icon-${Date.now()}.${ext}`;
    void run(async () => {
      const up = await client.storage.from('category-icons').upload(path, file, { contentType: file.type });
      if (up.error) return { error: up.error };
      return client.rpc('set_category_icon_image', { p_category: iconCategory.id, p_path: path });
    }, 'Picture saved', reload);
  };
  const removePicture = () => { if (client && iconCategory) void run(async () => client.rpc('set_category_icon_image', { p_category: iconCategory.id, p_path: null }), 'Picture removed', reload); };
  useEffect(() => {
    setDocs(""")
p.replace_once(A, "            <IconPicker value={iconCategory.icon} onPick={(n) => { void setIcon(n); }} disabled={busy} />\n",
"""            <IconPicker value={iconCategory.icon} onPick={(n) => { void setIcon(n); }} disabled={busy} />
            <Muted>Or upload your own picture (PNG, JPG or WebP, under 500 KB, best as a square with a transparent background). It is shown instead of the icon above, at the same size, in the customer app.</Muted>
            {iconCategory.icon_path && client ? <img alt={`Picture for ${iconCategory.name}`} src={client.storage.from('category-icons').getPublicUrl(iconCategory.icon_path).data.publicUrl} width={sizes.serviceIcon} height={sizes.serviceIcon} style={{ objectFit: 'contain' }} /> : null}
            <Row>
              <input type="file" accept="image/png,image/jpeg,image/webp" aria-label={`Upload a picture for ${iconCategory.name}`} disabled={busy} onChange={(e) => { uploadPicture(e.target.files?.[0]); e.target.value = ''; }} />
              {iconCategory.icon_path ? <Button label="Remove picture" variant="secondary" onClick={removePicture} disabled={busy} /> : null}
            </Row>
""")
p.replace_once(A, "import { spacing } from '@lelelolo/tokens';", "import { sizes, spacing } from '@lelelolo/tokens';")
p.apply()
