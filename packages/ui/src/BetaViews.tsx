import { useState } from 'react';
import { Modal, Pressable, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, fontWeights, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';
import type { BetaInfo, FeedbackKind, PlatformActions } from '@lelelolo/types';
import { Button } from './Button';
import { Card } from './Card';
import { TextField } from './TextField';
import { ToggleSwitch } from './ToggleSwitch';

/**
 * The small pill at the bottom right of every screen: "Beta · Feedback" while the beta is open, "Feedback" after. It opens a short message form
 * that records which screen it was sent from. Not shown to signed-out people (the message needs an account) or when `actions` is null.
 */
export const FeedbackButton = ({ actions, screen, beta }: { actions: PlatformActions | null; screen: string; beta: boolean }) => {
  const t = useT();
  const insets = useSafeAreaInsets();
  const [open, setOpen] = useState(false);
  const [kind, setKind] = useState<FeedbackKind>('feedback');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [thanks, setThanks] = useState(false);
  if (!actions) return null;

  const close = () => { setOpen(false); setError(null); setThanks(false); };
  const send = async () => {
    if (busy) return;
    setBusy(true); setError(null);
    const r = await actions.sendFeedback(kind, message, screen);
    setBusy(false);
    if (r.ok) { setMessage(''); setThanks(true); } else setError(r.message);
  };

  const label = t(beta ? 'beta.feedbackBeta' : 'beta.feedbackButton');
  return (
    <>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={label}
        onPress={() => setOpen(true)}
        style={({ pressed }) => ({
          position: 'absolute', right: spacing.lg, bottom: insets.bottom + minHitArea * 2, minHeight: minHitArea, paddingHorizontal: spacing.lg, justifyContent: 'center',
          borderRadius: radius.pill, backgroundColor: colors.primaryInk, opacity: pressed ? 0.85 : 1, borderWidth: sizes.borderThin, borderColor: colors.border,
        })}
      >
        <Text style={{ color: colors.onPrimaryInk, fontSize: fontSizes.caption, fontWeight: fontWeights.bold }}>{label}</Text>
      </Pressable>
      <Modal visible={open} animationType="slide" onRequestClose={close}>
        <View style={{ flex: 1, justifyContent: 'center', backgroundColor: colors.background, padding: spacing.lg }}>
          <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={{ flexGrow: 1, justifyContent: 'center' }}>
            <Card>
              <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: fontWeights.bold }}>{t('beta.feedbackTitle')}</Text>
              <ToggleSwitch label={t('plat.feedback.support')} value={kind === 'support'} onValueChange={(v) => setKind(v ? 'support' : 'feedback')} />
              <TextField label={t('plat.feedback.message')} value={message} onChangeText={setMessage} multiline maxLength={2000} />
              {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
              {thanks ? <Text accessibilityLiveRegion="polite" style={{ color: colors.success, fontSize: fontSizes.body }}>{t('plat.feedback.thanks')}</Text> : null}
              <Button label={busy ? t('common.sending') : t('plat.feedback.send')} onPress={() => { void send(); }} disabled={busy || message.trim().length === 0} />
              <Button label={t('beta.close')} variant="secondary" onPress={close} />
            </Card>
          </ScrollView>
        </View>
      </Modal>
    </>
  );
};

/** The note at the top of the Account tab while the beta is open: everything is free for now, paid plans come later. Nothing once the beta is over. */
export const BetaNote = ({ info, founding = false }: { info: BetaInfo; founding?: boolean }) => {
  const t = useT();
  if (!info.open && !founding) return null;
  return (
    <Card>
      {info.open ? <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('beta.note')}</Text> : null}
      {info.open && info.endsOn ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('beta.noteEnds', { date: info.endsOn })}</Text> : null}
      {founding ? <Text style={{ color: colors.primaryInk, fontSize: fontSizes.body, fontWeight: fontWeights.bold }}>{t('beta.foundingMine')}</Text> : null}
      {founding && info.reward ? <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('beta.foundingReward', { reward: info.reward })}</Text> : null}
    </Card>
  );
};
