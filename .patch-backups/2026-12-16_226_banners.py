"""Patch 226: Banners step 1 (migration 0065): promo pictures and a Hero placement."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("226_banners")
p.replace_once("packages/tokens/src/index.ts", "avatarSmall: 64, cardPhoto: 96, promoCard: 132,", "avatarSmall: 64, cardPhoto: 96, promoCard: 132, heroBanner: 160,")
A = "packages/types/src/account.ts"
p.replace_once(A, "sort_order: z.number().int(), active: z.boolean(),\n});\nexport type PromoRow", "sort_order: z.number().int(), active: z.boolean(),\n  picture_en_path: z.string().nullish(), picture_th_path: z.string().nullish(), placement: z.enum(['promo', 'hero']).default('promo'),\n});\nexport type PromoRow")
p.replace_once(A, "export type PromoView = { id: string; title: string; body: string; action: PromoAction; categoryId: string | null };", "export type PromoView = { id: string; title: string; body: string; action: PromoAction; categoryId: string | null; placement: 'promo' | 'hero'; /** Path in the public promo-pictures bucket: the Thai picture in Thai when there is one, else the English one. */ picturePath: string | null };")
p.replace_once(A, "  return { id: r.id, title: thai ? r.title_th : r.title_en, body: thai ? r.body_th : r.body_en, action: r.action, categoryId: r.category_id };", "  return { id: r.id, title: thai ? r.title_th : r.title_en, body: thai ? r.body_th : r.body_en, action: r.action, categoryId: r.category_id, placement: r.placement, picturePath: (thai ? r.picture_th_path : null) ?? r.picture_en_path ?? null };")
p.replace_once("packages/supabase/src/account.ts", "    async promos(): Promise<ApiResult<PromoView[]>> {", "    /** The public link of a promo picture. */\n    promoPictureUrl(path: string): string {\n      return client.storage.from('promo-pictures').getPublicUrl(path).data.publicUrl;\n    },\n    async promos(): Promise<ApiResult<PromoView[]>> {")
U = "packages/ui/src/AccountViews.tsx"
p.replace_once(U, "export const PromoCarousel = ({ promos, onOpen }: { promos: readonly PromoView[]; onOpen: (p: PromoView) => void }) => {", "export const PromoCarousel = ({ promos, onOpen, pictureUrl, hero = false }: { promos: readonly PromoView[]; onOpen: (p: PromoView) => void; pictureUrl?: (path: string) => string | null; hero?: boolean }) => {")
p.replace_once(U, """          {promos.map((p) => (
            <Pressable
              key={p.id}
              accessibilityRole="button"
              accessibilityLabel={`${p.title}. ${p.body}`}
              onPress={() => onOpen(p)}
              style={({ pressed }) => ({ width, minHeight: sizes.promoCard,""", """          {promos.map((p) => {
            const picture = p.picturePath && pictureUrl ? pictureUrl(p.picturePath) : null;
            if (picture) {
              return (
                <Pressable key={p.id} accessibilityRole="button" accessibilityLabel={`${p.title}. ${p.body}`} onPress={() => onOpen(p)} style={({ pressed }) => ({ width, opacity: pressed ? 0.9 : 1 })}>
                  <Image accessibilityIgnoresInvertColors source={{ uri: picture }} resizeMode="cover" style={{ width, height: hero ? sizes.heroBanner : sizes.promoCard, borderRadius: radius.lg, backgroundColor: colors.primarySoft }} />
                </Pressable>
              );
            }
            return (
            <Pressable
              key={p.id}
              accessibilityRole="button"
              accessibilityLabel={`${p.title}. ${p.body}`}
              onPress={() => onOpen(p)}
              style={({ pressed }) => ({ width, minHeight: sizes.promoCard,""")
p.replace_once(U, """              </View>
            </Pressable>
          ))}
        </ScrollView>""", """              </View>
            </Pressable>
            );
          })}
        </ScrollView>""")
W = "apps/customer/src/home/CustomerWidgets.tsx"
p.replace_once(W, "  return <PromoCarousel promos={promos} onOpen={open} />;", """  const pictureUrl = (path: string) => (apis ? apis.account.promoPictureUrl(path) : null);
  // Hero banners (with a picture) sit in the big spot first; every other promo goes in the carousel below.
  const heroes = promos.filter((x) => x.placement === 'hero' && x.picturePath !== null);
  const cards = promos.filter((x) => !heroes.includes(x));
  return (
    <>
      <PromoCarousel promos={heroes} onOpen={open} pictureUrl={pictureUrl} hero />
      <PromoCarousel promos={cards} onOpen={open} pictureUrl={pictureUrl} />
    </>
  );""")
E = "apps/web/src/components/PromoEditor.tsx"
p.replace_once(E, "category_id, starts_at, ends_at, sort_order, active').order('sort_order')", "category_id, starts_at, ends_at, sort_order, active, picture_en_path, picture_th_path, placement').order('sort_order')")
p.replace_once(E, "sort: string; active: boolean };", "sort: string; active: boolean; placement: 'promo' | 'hero'; pictureEn: string | null; pictureTh: string | null };")
p.replace_once(E, "sort: '0', active: true };", "sort: '0', active: true, placement: 'promo', pictureEn: null, pictureTh: null };")
p.replace_once(E, "    const ok = await run(() => client.rpc('save_promo', {", "    const saved = await client.rpc('save_promo', {")
p.replace_once(E, """      p_sort: Number(draft.sort.trim()), p_active: draft.active,
    }), 'Promo saved.', promos.reload);
    if (ok) setDraft(null);
  };""", """      p_sort: Number(draft.sort.trim()), p_active: draft.active,
    });
    if (saved.error) { setProblem(saved.error.message); return; }
    const id = typeof saved.data === 'string' ? saved.data : draft.id;
    const ok = await run(async () => (id ? client.rpc('set_promo_placement', { p_promo: id, p_placement: draft.placement }) : { error: { message: 'The promo could not be saved.' } }), 'Promo saved.', promos.reload);
    if (ok) setDraft(null);
  };
  const pictureTypes: Readonly<Record<string, string>> = { 'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp' };
  const uploadPicture = (lang: 'en' | 'th', file: File | undefined) => {
    if (!client || !draft?.id || !file) return;
    const ext = pictureTypes[file.type];
    if (!ext) { setProblem('Use a PNG, JPG or WebP picture.'); return; }
    if (file.size > 1_000_000) { setProblem('The picture is too large. Keep it under 1 MB.'); return; }
    setProblem(null);
    const id = draft.id;
    const path = `${id}/${lang}-${Date.now()}.${ext}`;
    void run(async () => {
      const up = await client.storage.from('promo-pictures').upload(path, file, { contentType: file.type });
      if (up.error) return { error: up.error };
      return client.rpc('set_promo_picture', { p_promo: id, p_lang: lang, p_path: path });
    }, 'Picture saved.', promos.reload).then((ok) => { if (ok) set(lang === 'en' ? { pictureEn: path } : { pictureTh: path }); });
  };
  const removePicture = (lang: 'en' | 'th') => {
    if (!client || !draft?.id) return;
    const id = draft.id;
    void run(async () => client.rpc('set_promo_picture', { p_promo: id, p_lang: lang, p_path: null }), 'Picture removed.', promos.reload).then((ok) => { if (ok) set(lang === 'en' ? { pictureEn: null } : { pictureTh: null }); });
  };
  const pictureField = (lang: 'en' | 'th', path: string | null) => (
    <div style={{ display: 'flex', flexDirection: 'column', gap: spacing.sm }}>
      <Muted>{lang === 'en' ? 'Picture (English, used when there is no Thai picture)' : 'Picture (Thai, optional)'}</Muted>
      {path && client ? <img alt={`Promo picture in ${lang === 'en' ? 'English' : 'Thai'}`} src={client.storage.from('promo-pictures').getPublicUrl(path).data.publicUrl} style={{ maxWidth: sizes.pageForm, borderRadius: radius.md }} /> : null}
      <Row>
        <input type="file" accept="image/png,image/jpeg,image/webp" aria-label={`Upload the ${lang === 'en' ? 'English' : 'Thai'} picture`} disabled={busy} onChange={(e) => { uploadPicture(lang, e.target.files?.[0]); e.target.value = ''; }} />
        {path ? <Button label="Remove picture" variant="secondary" onClick={() => removePicture(lang)} disabled={busy} /> : null}
      </Row>
    </div>
  );""")
p.replace_once(E, "    starts: day(p.starts_at), ends: day(p.ends_at), sort: String(p.sort_order), active: p.active,\n  });", "    starts: day(p.starts_at), ends: day(p.ends_at), sort: String(p.sort_order), active: p.active,\n    placement: p.placement, pictureEn: p.picture_en_path ?? null, pictureTh: p.picture_th_path ?? null,\n  });")
p.replace_once(E, "          <Select label=\"Tapping it\"", """          <Select label="Where it shows" value={draft.placement} onChange={(v) => set({ placement: v === 'hero' ? 'hero' : 'promo' })} options={[{ value: 'promo', label: 'Promo carousel (swipeable cards)' }, { value: 'hero', label: 'Hero banner (big picture at the top; needs a picture)' }]} />
          {draft.id ? (
            <>
              {pictureField('en', draft.pictureEn)}
              {pictureField('th', draft.pictureTh)}
              <Muted>A promo with a picture shows only the picture, so put any words in the picture. Best as a wide picture (about 2 to 1), PNG, JPG or WebP, under 1 MB.</Muted>
            </>
          ) : <Muted>Save the promo first, then add its picture.</Muted>}
          <Select label="Tapping it\"""")
p.replace_once(E, "import { promoActions,", "import { radius, sizes, spacing } from '@lelelolo/tokens';\nimport { promoActions,")
p.apply()
