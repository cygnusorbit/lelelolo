import { useState } from 'react';
import { Linking, Modal, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, fontWeights, spacing } from '@lelelolo/tokens';
import { Button } from './Button';
import { Card } from './Card';
import { LanguageToggle } from './LanguageToggle';
import { ToggleSwitch } from './ToggleSwitch';

type Step = 'language' | 'location' | 'notifications' | 'terms';
const STEPS: readonly Step[] = ['language', 'location', 'notifications', 'terms'];

export type OnboardingFlowProps = {
  /** Asks the phone for location permission. Resolves true when allowed. The answer only changes the message shown, never blocks. */
  askLocation: () => Promise<boolean>;
  /** Asks the phone for notification permission. Resolves true when allowed. */
  askNotifications: () => Promise<boolean>;
  termsUrl: string | null;
  privacyUrl: string | null;
  /** Called once, from the last step, with the analytics choice (off unless the person switched it on). */
  onFinish: (analytics: boolean) => void;
};

/**
 * The first-run flow: language, location, notifications, then terms and the analytics choice. Every permission step can be skipped, and every
 * choice can be changed later in Settings. Only accepting the terms is required to continue.
 */
export const OnboardingFlow = ({ askLocation, askNotifications, termsUrl, privacyUrl, onFinish }: OnboardingFlowProps) => {
  const t = useT();
  const insets = useSafeAreaInsets();
  const [index, setIndex] = useState(0);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [accepted, setAccepted] = useState(false);
  const [analytics, setAnalytics] = useState(false);
  const step = STEPS[index] ?? 'terms';

  const next = () => { setResult(null); setIndex((i) => Math.min(i + 1, STEPS.length - 1)); };
  const ask = async (job: () => Promise<boolean>, allowed: string, denied: string) => {
    if (busy) return;
    setBusy(true);
    const granted = await job();
    setBusy(false);
    setResult(granted ? allowed : denied);
  };

  return (
    <Modal visible animationType="fade" onRequestClose={() => undefined}>
      <ScrollView style={{ backgroundColor: colors.background }} contentContainerStyle={{ flexGrow: 1, justifyContent: 'center', padding: spacing.lg, paddingTop: insets.top + spacing.lg, paddingBottom: insets.bottom + spacing.lg, gap: spacing.lg }}>
        <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('onb.step', { n: index + 1, total: STEPS.length })}</Text>
        <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: fontWeights.bold }}>{t(`onb.${step}.title`)}</Text>
        <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t(`onb.${step}.body`)}</Text>

        {step === 'language' ? <Card><LanguageToggle /></Card> : null}

        {step === 'terms' ? (
          <Card>
            <ToggleSwitch label={t('onb.terms.accept')} value={accepted} onValueChange={setAccepted} />
            <ToggleSwitch label={t('plat.analytics')} value={analytics} onValueChange={setAnalytics} />
            <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('onb.terms.analyticsNote')}</Text>
            {termsUrl ? <Button label={t('onb.terms.read')} variant="secondary" onPress={() => { void Linking.openURL(termsUrl); }} /> : null}
            {privacyUrl ? <Button label={t('onb.terms.readPrivacy')} variant="secondary" onPress={() => { void Linking.openURL(privacyUrl); }} /> : null}
          </Card>
        ) : null}

        {result ? <Text accessibilityLiveRegion="polite" style={{ color: colors.text, fontSize: fontSizes.body }}>{result}</Text> : null}

        {step === 'language' ? <Button label={t('onb.continue')} onPress={next} /> : null}
        {step === 'location' ? (
          <View style={{ gap: spacing.sm }}>
            {result ? <Button label={t('onb.continue')} onPress={next} /> : <Button label={t('onb.location.allow')} onPress={() => { void ask(askLocation, t('onb.location.allowed'), t('onb.location.denied')); }} disabled={busy} />}
            {result ? null : <Button label={t('onb.location.pick')} variant="secondary" onPress={next} />}
          </View>
        ) : null}
        {step === 'notifications' ? (
          <View style={{ gap: spacing.sm }}>
            {result ? <Button label={t('onb.continue')} onPress={next} /> : <Button label={t('onb.notifications.allow')} onPress={() => { void ask(askNotifications, t('onb.notifications.allowed'), t('onb.notifications.denied')); }} disabled={busy} />}
            {result ? null : <Button label={t('onb.notifications.skip')} variant="secondary" onPress={next} />}
          </View>
        ) : null}
        {step === 'terms' ? <Button label={t('onb.start')} onPress={() => onFinish(analytics)} disabled={!accepted} /> : null}
      </ScrollView>
    </Modal>
  );
};
