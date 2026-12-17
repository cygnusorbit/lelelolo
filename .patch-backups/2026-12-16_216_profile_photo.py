"""Patch 216: a profile photo for customers (migration 0060). Picked on Edit profile, shown on the Account profile card."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("216_profile_photo")
T = "packages/types/src/account.ts"
p.replace_once(T, "email: z.string().nullable(), preferred_payment: z.enum(paymentMethods).nullable(),\n});", "email: z.string().nullable(), preferred_payment: z.enum(paymentMethods).nullable(), avatar_path: z.string().nullable().optional(),\n});")
p.replace_once(T, "preferredPayment: PaymentMethodValue | null };\nexport const toMyProfile", "preferredPayment: PaymentMethodValue | null; avatarPath: string | null };\nexport const toMyProfile")
p.replace_once(T, "preferredPayment: r.preferred_payment });", "preferredPayment: r.preferred_payment, avatarPath: r.avatar_path ?? null });")
A = "packages/supabase/src/account.ts"
p.replace_once(A, "import { failed, ok, unexpected, type ApiResult } from './result';", "import { translate } from '@lelelolo/i18n';\nimport { MAX_PHOTO_BYTES, readWithFetch, type ReadFile } from './photos';\nimport { failed, ok, unexpected, type ApiResult } from './result';\n\nexport const AVATAR_BUCKET = 'avatars';")
p.replace_once(A, "export const createAccountApi = (client: SupabaseClient, getUserId: () => string | null) => {", "export const createAccountApi = (client: SupabaseClient, getUserId: () => string | null, readFile: ReadFile = readWithFetch) => {")
p.replace_once(A, ".select('display_name, phone, email, preferred_payment').eq('id', userId)", ".select('display_name, phone, email, preferred_payment, avatar_path').eq('id', userId)")
p.replace_once(A, "    updateProfile: (d: ProfileDraft)",
"""    avatarUrl: (path: string): string => client.storage.from(AVATAR_BUCKET).getPublicUrl(path).data.publicUrl,
    /** Uploads the picked picture into the person's own folder and records it on the profile. Resolves to the stored path. */
    async uploadAvatar(uri: string): Promise<ApiResult<string>> {
      const userId = getUserId();
      if (!userId) return unexpected();
      let bytes: ArrayBuffer;
      try { bytes = await readFile(uri); } catch { return { ok: false, message: translate('photo.readFailedPick') }; }
      if (bytes.byteLength === 0) return { ok: false, message: translate('photo.empty') };
      if (bytes.byteLength > MAX_PHOTO_BYTES) return { ok: false, message: translate('photo.tooLarge') };
      const path = `${userId}/me-${Date.now()}.jpg`;
      const up = await client.storage.from(AVATAR_BUCKET).upload(path, bytes, { contentType: 'image/jpeg', upsert: true });
      if (up.error) return { ok: false, message: translate('photo.uploadFailed') };
      const { error } = await client.rpc('set_my_avatar', { p_path: path });
      return error ? failed(error) : ok(path);
    },
    clearAvatar: (): Promise<ApiResult<null>> => call('set_my_avatar', { p_path: null }),
    updateProfile: (d: ProfileDraft)""")
U = "packages/ui/src/AccountViews.tsx"
p.replace_once(U, "export const ProfileHeader = ({ profile, onEdit }: { profile: MyProfile | null; onEdit: () => void }) => {", "export const ProfileHeader = ({ profile, onEdit, avatarUrl }: { profile: MyProfile | null; onEdit: () => void; avatarUrl?: string | null }) => {")
p.replace_once(U, "        {initialOf(name) ? <Text style={{ ...nativeText.h1, color: colors.onPrimaryInk }}>{initialOf(name)}</Text> : <AppIcon name=\"person\" size={sizes.tileIcon} color={colors.onPrimaryInk} />}",
"        {avatarUrl ? <Image accessibilityIgnoresInvertColors source={{ uri: avatarUrl }} style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill }} /> : initialOf(name) ? <Text style={{ ...nativeText.h1, color: colors.onPrimaryInk }}>{initialOf(name)}</Text> : <AppIcon name=\"person\" size={sizes.tileIcon} color={colors.onPrimaryInk} />}")
C = "apps/customer/app/(tabs)/account.tsx"
p.replace_once(C, "<ProfileHeader profile={profile} onEdit={() => router.push('/edit-profile')} />", "<ProfileHeader profile={profile} avatarUrl={profile?.avatarPath && apis ? apis.account.avatarUrl(profile.avatarPath) : null} onEdit={() => router.push('/edit-profile')} />")
p.create("apps/customer/src/components/AvatarPicker.tsx", """import { useCallback, useEffect, useState } from 'react';
import { Image, Text, View } from 'react-native';
import * as ImagePicker from 'expo-image-picker';
import { useT } from '@lelelolo/i18n';
import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { AppIcon, Button } from '@lelelolo/ui';
import { useApis } from '../state/session';

/** The profile photo on Edit profile: Add photo / Change photo picks a square picture, Remove photo clears it. */
export const AvatarPicker = () => {
  const t = useT();
  const apis = useApis();
  const [path, setPath] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.account.profile().then((r) => { if (alive && r.ok) setPath(r.data.avatarPath); });
    return () => { alive = false; };
  }, [apis]);
  const pick = useCallback(async () => {
    if (!apis) return;
    setError(null);
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) { setError(t('vp.allowPhotos')); return; }
    const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], allowsEditing: true, aspect: [1, 1], quality: 0.7 });
    const uri = res.assets?.[0]?.uri;
    if (res.canceled || !uri) return;
    setBusy(true);
    const r = await apis.account.uploadAvatar(uri);
    setBusy(false);
    if (r.ok) setPath(r.data); else setError(r.message);
  }, [apis, t]);
  const remove = useCallback(async () => {
    if (!apis) return;
    setError(null); setBusy(true);
    const r = await apis.account.clearAvatar();
    setBusy(false);
    if (r.ok) setPath(null); else setError(r.message);
  }, [apis]);
  return (
    <View style={{ alignItems: 'center', gap: spacing.md }}>
      <View style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.pill, backgroundColor: colors.primaryInk, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' }}>
        {path && apis ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.account.avatarUrl(path) }} style={{ width: sizes.avatar, height: sizes.avatar }} /> : <AppIcon name="person" size={sizes.tileIcon} color={colors.onPrimaryInk} />}
      </View>
      <Button label={path ? t('acct.photoChange') : t('acct.photoAdd')} variant="secondary" disabled={busy} onPress={() => { void pick(); }} />
      {path ? <Button label={t('acct.photoRemove')} variant="secondary" disabled={busy} onPress={() => { void remove(); }} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
    </View>
  );
};
""")
E = "apps/customer/app/edit-profile.tsx"
p.replace_once(E, "import { useApis, useAuth } from '../src/state/session';", "import { AvatarPicker } from '../src/components/AvatarPicker';\nimport { useApis, useAuth } from '../src/state/session';")
p.replace_once(E, ": <ProfileEditor actions={apis.account} />}", ": <><AvatarPicker /><ProfileEditor actions={apis.account} /></>}")
for lang, rows in (("en", ["'acct.photoAdd': 'Add photo'", "'acct.photoChange': 'Change photo'", "'acct.photoRemove': 'Remove photo'"]), ("th", ["'acct.photoAdd': 'เพิ่มรูป'", "'acct.photoChange': 'เปลี่ยนรูป'", "'acct.photoRemove': 'ลบรูป'"])):
    anchor = "  'acct.editProfile': 'Edit profile'," if lang == "en" else "  'acct.editProfile': 'แก้ไขโปรไฟล์',"
    p.replace_once(f"packages/i18n/src/messages/{lang}.ts", anchor, anchor + "\n" + "\n".join("  " + r + "," for r in rows))
p.apply()
