import * as ImagePicker from 'expo-image-picker';
import { useCallback, useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { requirementLines, verificationProgress, type DocumentView } from '@lelelolo/types';
import { Button, Card, Screen } from '@lelelolo/ui';
import { useApis, useAuth } from '../src/state/AuthProvider';

/** Documents your category asks for (for example a licence). Staff check each one; when all are approved the shop shows a verified badge. */
export default function Documents() {
  const t = useT();
  const apis = useApis();
  const { userId } = useAuth();
  const [required, setRequired] = useState<string[]>([]);
  const [docs, setDocs] = useState<DocumentView[]>([]);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!apis || !userId) return;
    const [req, mine] = await Promise.all([apis.verification.myRequirements(userId), apis.verification.myDocuments(userId)]);
    if (req.ok) setRequired(req.data);
    if (mine.ok) setDocs(mine.data);
    const bad = [req, mine].find((r) => !r.ok);
    setMessage(bad && !bad.ok ? bad.message : null);
  }, [apis, userId]);
  useEffect(() => { void load(); }, [load]);

  const send = async (label: string, uri: string, type: string) => {
    if (!apis || !userId) return;
    const r = await apis.verification.submit(userId, label, uri, type);
    setMessage(r.ok ? t('doc.sent') : r.message);
    if (r.ok) await load();
  };
  const pickPhoto = async (label: string) => {
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) { setMessage(t('vp.allowPhotos')); return; }
    const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], quality: 0.8 });
    const a = res.assets?.[0];
    if (!res.canceled && a) await send(label, a.uri, a.mimeType === 'image/png' || a.mimeType === 'image/webp' ? a.mimeType : 'image/jpeg');
  };

  if (!apis) return <Screen><Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('common.loading')}</Text></Screen>;
  const lines = requirementLines(required, docs);
  const progress = verificationProgress(lines);
  return (
    <Screen scroll>
      {message ? <Text accessibilityLiveRegion="polite" style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{message}</Text> : null}
      {lines.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('doc.none')}</Text> : (
        <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('doc.progress', { done: progress.approved, total: progress.total })}</Text>
      )}
      {lines.map((l) => (
        <Card key={l.label}>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{l.label}</Text>
          <Text style={{ color: l.status === 'rejected' ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{t(`doc.status.${l.status}`)}</Text>
          {l.status === 'rejected' && l.reason ? <Text style={{ color: colors.danger, fontSize: fontSizes.caption }}>{t('doc.reason', { reason: l.reason })}</Text> : null}
          {l.status !== 'approved' ? (
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
              <Button label={t('doc.sendPhoto')} variant="secondary" onPress={() => { void pickPhoto(l.label); }} />
            </View>
          ) : null}
        </Card>
      ))}
    </Screen>
  );
}
