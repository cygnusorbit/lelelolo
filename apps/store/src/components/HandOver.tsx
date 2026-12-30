import { useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { isCompletionCode, photoLabel, type StoreOrderView } from '@lelelolo/types';
import { Button, TextField } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';
import { takePhoto } from '../state/takePhoto';

/** A pickup at the counter: a proof photo (needed for every order that is done) and the customer's code, then Mark as done. The photo is kept when the code was wrong. */
export const HandOver = ({ order, onChanged }: { order: StoreOrderView; onChanged: () => Promise<void> }) => {
  const t = useT();
  const apis = useApis();
  const [photo, setPhoto] = useState<string | null>(null);
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const addPhoto = async () => {
    setError(null);
    try {
      const uri = await takePhoto();
      if (uri) setPhoto(uri); else setError(t('vd.noPhoto'));
    } catch {
      setError(t('vd.photoFailed'));
    }
  };
  const done = async () => {
    if (!apis || !photo) return;
    setBusy(true); setError(null);
    const r = await apis.photos.handOver(order.id, photo, code);
    if (r.ok) await onChanged(); else setError(r.message);
    setBusy(false);
  };
  return (
    <>
      <Button label={t('vd.addPhoto', { kind: photoLabel.proof.toLowerCase() })} variant={photo ? 'secondary' : 'primary'} disabled={busy} onPress={() => { void addPhoto(); }} />
      <TextField kind="integer" label={t('trust.code.enter')} value={code} onChangeText={setCode} keyboardType="number-pad" maxLength={4} />
      <Text style={{ ...nativeText.caption }}>{t('store.codeHelp')}</Text>
      <Button label={busy ? t('vd.uploading') : t('action.markDone')} disabled={busy || !photo || (code.trim() !== '' && !isCompletionCode(code))} onPress={() => { void done(); }} />
      <Text accessibilityLiveRegion="polite" style={{ ...nativeText.caption }}>{t(photo ? 'store.photoAdded' : 'action.proofFirst')}</Text>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
    </>
  );
};
