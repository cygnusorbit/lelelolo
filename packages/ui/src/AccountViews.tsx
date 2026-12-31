import { useCallback, useEffect, useState } from 'react';
import { Image, Linking, Platform, Pressable, ScrollView, Share, Text, View, type LayoutChangeEvent, type NativeScrollEvent, type NativeSyntheticEvent } from 'react-native';
import { Chip } from './Chip';
import { useT } from '@lelelolo/i18n';
import { colors, minHitArea, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import {
  dialable, formatMoney, lineChatUrl, initialOf, paymentLabel, paymentMethods, placeKindLabel, placeKinds, placeProblem, profileProblem, sortPlaces, sosMessage,
  type AccountSettings, type Brand, type EmergencyContact, type FeedbackKind, type MyProfile, type PaymentMethodValue, type PlaceDraft, type PlaceKind,
  type PlatformActions, type ProfileDraft, type PromoView, type SavedPlace,
} from '@lelelolo/types';
import { AppIcon, type IconName } from './AppIcon';
import { Button } from './Button';
import { Card } from './Card';
import { confirmAction } from './confirm';
import { MenuGroup, MenuRow } from './HomeViews';
import { TextField } from './TextField';
import { ToggleSwitch } from './ToggleSwitch';
import { H3 } from './Typography';

// Grab-style Account, Saved Places, Safety Centre, Help Centre and the two home widgets (wallet strip, promo carousel).
// Screens pass the data and the actions in; nothing here talks to the server directly.

type Result = { ok: true } | { ok: false; message: string };
type ResultOf<T> = { ok: true; data: T } | { ok: false; message: string };

const Note = ({ text, danger = false }: { text: string; danger?: boolean }) => (
  <Text accessibilityLiveRegion="polite" style={{ ...nativeText.caption, color: danger ? colors.danger : colors.textMuted }}>{text}</Text>
);

/** Runs one job at a time and keeps its error or success line. */
const useJob = () => {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const run = useCallback(async (job: () => Promise<Result | ResultOf<unknown>>, done?: () => void): Promise<boolean> => {
    if (busy) return false;
    setBusy(true); setError(null); setInfo(null);
    const r = await job();
    setBusy(false);
    if (r.ok) { done?.(); return true; }
    setError(r.message);
    return false;
  }, [busy]);
  return { busy, error, info, setError, setInfo, run };
};

// ----- Account tab -----

/** The top of the Account tab: round picture with the first letter, name, phone and "Edit profile". */
export const ProfileHeader = ({ profile, onEdit, avatarUrl }: { profile: MyProfile | null; onEdit: () => void; avatarUrl?: string | null }) => {
  const t = useT();
  const name = profile?.name ?? null;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${name ?? t('acct.addName')}, ${t('acct.editProfile')}`}
      onPress={onEdit}
      style={({ pressed }) => ({ flexDirection: 'row', alignItems: 'center', gap: spacing.lg, padding: spacing.lg, borderRadius: radius.lg, backgroundColor: colors.primarySoft, opacity: pressed ? 0.85 : 1 })}
    >
      <View style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill, backgroundColor: colors.primaryInk, alignItems: 'center', justifyContent: 'center' }}>
        {avatarUrl ? <Image accessibilityIgnoresInvertColors source={{ uri: avatarUrl }} style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill }} /> : initialOf(name) ? <Text style={{ ...nativeText.h1, color: colors.onPrimaryInk }}>{initialOf(name)}</Text> : <AppIcon name="person" size={sizes.tileIcon} color={colors.onPrimaryInk} />}
      </View>
      <View style={{ flex: 1, gap: spacing.xs }}>
        <Text numberOfLines={1} style={{ ...nativeText.h1 }}>{name ?? t('acct.addName')}</Text>
        {profile?.phone ? <Text style={{ ...nativeText.bodyMuted }}>{profile.phone}</Text> : null}
        <Text style={{ ...nativeText.h3, color: colors.primaryInk }}>{t('acct.editProfile')}</Text>
      </View>
      <AppIcon name="chevron-forward" color={colors.textMuted} />
    </Pressable>
  );
};

/** White-label franchises: "<name>, powered by lelelolo" with the franchise logo. Nothing is shown for a Standard franchise or while loading. */
export const BrandBadge = ({ brand }: { brand: (Brand & { logoUrl: string | null }) | null }) => {
  const t = useT();
  const name = brand?.displayName ?? null;
  if (!brand || !name) return null;
  const label = t('brand.poweredBy', { name });
  return (
    <View accessible accessibilityLabel={label} style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md, paddingHorizontal: spacing.lg }}>
      {brand.logoUrl ? <Image accessibilityLabel={t('brand.logoLabel', { name })} source={{ uri: brand.logoUrl }} resizeMode="contain" style={{ width: sizes.tileIcon, height: sizes.tileIcon, borderRadius: radius.sm }} /> : null}
      <Text style={{ ...nativeText.caption, flex: 1 }}>{label}</Text>
    </View>
  );
};

/** Name, email and the payment method new orders start with. Empty fields clear the saved value. */
export const ProfileForm = ({ profile, onSave }: { profile: MyProfile; onSave: (d: ProfileDraft) => Promise<Result> }) => {
  const t = useT();
  const [name, setName] = useState(profile.name ?? '');
  const [email, setEmail] = useState(profile.email ?? '');
  const [pay, setPay] = useState<PaymentMethodValue | null>(profile.preferredPayment);
  const job = useJob();
  const save = () => {
    const draft = { name, email, preferredPayment: pay };
    const problem = profileProblem(draft);
    if (problem) { job.setError(t(problem)); return; }
    void job.run(() => onSave(draft), () => job.setInfo(t('acct.saved')));
  };
  return (
    <View style={{ gap: spacing.lg }}>
      <TextField kind="name" label={t('acct.name')} value={name} onChangeText={setName} maxLength={60} />
      <View style={{ gap: spacing.xs }}>
        <H3>{t('acct.phone')}</H3>
        <Text style={{ ...nativeText.bodyMuted }}>{profile.phone ?? '-'}</Text>
        <Note text={t('acct.phoneHelp')} />
      </View>
      <TextField kind="email" label={t('acct.email')} value={email} onChangeText={setEmail} keyboardType="email-address" maxLength={254} placeholder={t('acct.emailHint')} />
      <View style={{ gap: spacing.sm }}>
        <H3>{t('acct.preferredPayment')}</H3>
        <Note text={t('acct.preferredPaymentHelp')} />
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
          <Chip label={t('acct.noPreference')} selected={pay === null} onPress={() => setPay(null)} />
          {paymentMethods.map((m) => <Chip key={m} label={paymentLabel[m]} selected={m === pay} onPress={() => setPay(m)} />)}
        </View>
      </View>
      {job.error ? <Note text={job.error} danger /> : null}
      {job.info ? <Note text={job.info} /> : null}
      <Button label={job.busy ? t('common.saving') : t('common.save')} onPress={save} disabled={job.busy} />
    </View>
  );
};

/** The Grab-style wallet strip on Home: coins (with their money value) and level, tap to open Rewards. */
export const WalletStrip = ({ coins, valueMinor, level, onPress }: { coins: number; valueMinor: number | null; level: number; onPress: () => void }) => {
  const t = useT();
  const cell = (icon: IconName, top: string, bottom: string) => (
    <View style={{ flex: 1, flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
      <View style={{ width: sizes.rowIcon, height: sizes.rowIcon, borderRadius: radius.pill, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
        <AppIcon name={icon} color={colors.primaryInk} />
      </View>
      <View style={{ flex: 1 }}>
        <Text numberOfLines={1} style={{ ...nativeText.h3 }}>{top}</Text>
        <Text numberOfLines={1} style={{ ...nativeText.caption }}>{bottom}</Text>
      </View>
    </View>
  );
  const coinsText = t('wallet.coins', { n: coins });
  const valueText = valueMinor === null ? t('wallet.coinsLabel') : t('wallet.worth', { amount: formatMoney(valueMinor) });
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${coinsText}, ${valueText}, ${t('rewards.level', { n: level })}`}
      onPress={onPress}
      style={({ pressed }) => ({ flexDirection: 'row', gap: spacing.md, padding: spacing.md, borderRadius: radius.lg, backgroundColor: colors.background, borderWidth: sizes.borderThin, borderColor: colors.border, opacity: pressed ? 0.85 : 1 })}
    >
      {cell('wallet-outline', coinsText, valueText)}
      <View style={{ width: sizes.borderThin, backgroundColor: colors.border }} />
      {cell('trophy-outline', t('rewards.level', { n: level }), t('wallet.seeRewards'))}
    </Pressable>
  );
};

/** Promotions as swipeable cards, one per page, with dots underneath. */
export const PromoCarousel = ({ promos, onOpen, pictureUrl, hero = false }: { promos: readonly PromoView[]; onOpen: (p: PromoView) => void; pictureUrl?: (path: string) => string | null; hero?: boolean }) => {
  const t = useT();
  const [width, setWidth] = useState(0);
  const [page, setPage] = useState(0);
  if (promos.length === 0) return null;
  const onScroll = (e: NativeSyntheticEvent<NativeScrollEvent>) => {
    if (width > 0) setPage(Math.max(0, Math.min(promos.length - 1, Math.round(e.nativeEvent.contentOffset.x / width))));
  };
  return (
    <View onLayout={(e: LayoutChangeEvent) => setWidth(e.nativeEvent.layout.width)} style={{ gap: spacing.sm }}>
      {width > 0 ? (
        <ScrollView horizontal pagingEnabled showsHorizontalScrollIndicator={false} onMomentumScrollEnd={onScroll} accessibilityLabel={t('promo.carousel')}>
          {promos.map((p) => {
            const picture = p.picturePath && pictureUrl ? pictureUrl(p.picturePath) : null;
            if (picture) {
              return (
                <Pressable key={p.id} accessibilityRole="button" accessibilityLabel={`${p.title}. ${p.body}`} onPress={() => onOpen(p)} style={({ pressed }) => ({ width, gap: spacing.sm, opacity: pressed ? 0.9 : 1 })}>
                  <Image accessibilityIgnoresInvertColors source={{ uri: picture }} resizeMode="cover" style={{ width, height: hero ? sizes.heroBanner : sizes.promoCard, borderRadius: radius.lg, backgroundColor: colors.primarySoft }} />
                  {hero ? (
                    <>
                      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
                        <Text numberOfLines={2} style={{ ...nativeText.h1, flexShrink: 1 }}>{p.title}</Text>
                        <View style={{ width: sizes.buttonSmall, height: sizes.buttonSmall, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: 'center', justifyContent: 'center' }}>
                          <AppIcon name="chevron-forward" color={colors.text} />
                        </View>
                      </View>
                      {p.body !== '' ? <Text numberOfLines={2} style={{ ...nativeText.body }}>{p.body}</Text> : null}
                    </>
                  ) : null}
                </Pressable>
              );
            }
            return (
            <Pressable
              key={p.id}
              accessibilityRole="button"
              accessibilityLabel={`${p.title}. ${p.body}`}
              onPress={() => onOpen(p)}
              style={({ pressed }) => ({ width, minHeight: sizes.promoCard, padding: spacing.lg, borderRadius: radius.lg, backgroundColor: colors.primaryInk, justifyContent: 'space-between', gap: spacing.sm, opacity: pressed ? 0.9 : 1 })}
            >
              <View style={{ gap: spacing.xs }}>
                <Text numberOfLines={2} style={{ ...nativeText.h2, color: colors.onPrimaryInk }}>{p.title}</Text>
                {p.body !== '' ? <Text numberOfLines={3} style={{ ...nativeText.body, color: colors.onPrimaryInk }}>{p.body}</Text> : null}
              </View>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs }}>
                <Text style={{ ...nativeText.h3, color: colors.onPrimaryInk }}>{t('promo.open')}</Text>
                <AppIcon name="arrow-forward" color={colors.onPrimaryInk} />
              </View>
            </Pressable>
            );
          })}
        </ScrollView>
      ) : null}
      {promos.length > 1 ? (
        <View accessibilityLabel={t('promo.page', { n: page + 1, total: promos.length })} style={{ flexDirection: 'row', justifyContent: 'center', gap: spacing.xs }}>
          {promos.map((p, i) => <View key={p.id} style={{ width: i === page ? spacing.lg : spacing.sm, height: spacing.sm, borderRadius: radius.pill, backgroundColor: i === page ? colors.primaryInk : colors.border }} />)}
        </View>
      ) : null}
    </View>
  );
};

/** Promotions as a sideways row of cards (Grab: the cards under the hero). A card with a picture shows the picture; the others show the title and text on the brand colour. */
export const PromoRow = ({ promos, onOpen, pictureUrl }: { promos: readonly PromoView[]; onOpen: (p: PromoView) => void; pictureUrl?: (path: string) => string | null }) => {
  const t = useT();
  if (promos.length === 0) return null;
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.md, paddingRight: spacing.lg }} accessibilityLabel={t('promo.carousel')}>
      {promos.map((p) => {
        const picture = p.picturePath && pictureUrl ? pictureUrl(p.picturePath) : null;
        return (
          <Pressable key={p.id} accessibilityRole="button" accessibilityLabel={`${p.title}. ${p.body}`} onPress={() => onOpen(p)} style={({ pressed }) => ({ width: sizes.railCard, opacity: pressed ? 0.9 : 1 })}>
            {picture ? (
              <Image accessibilityIgnoresInvertColors source={{ uri: picture }} resizeMode="cover" style={{ width: sizes.railCard, height: sizes.promoCard, borderRadius: radius.lg, backgroundColor: colors.primarySoft }} />
            ) : (
              <View style={{ width: sizes.railCard, minHeight: sizes.promoCard, padding: spacing.lg, borderRadius: radius.lg, backgroundColor: colors.primaryInk, gap: spacing.xs }}>
                <Text numberOfLines={2} style={{ ...nativeText.h2, color: colors.onPrimaryInk }}>{p.title}</Text>
                {p.body !== '' ? <Text numberOfLines={3} style={{ ...nativeText.body, color: colors.onPrimaryInk }}>{p.body}</Text> : null}
              </View>
            )}
          </Pressable>
        );
      })}
    </ScrollView>
  );
};

/** A small grey line with the app's version, at the bottom of Settings. */
export const AppVersion = ({ version }: { version: string | null }) => {
  const t = useT();
  return <Text style={{ ...nativeText.caption, textAlign: 'center' }}>{t('acct.version', { version: version ?? '-' })}</Text>;
};

// ----- Saved places -----

const placeIcon: Record<PlaceKind, IconName> = { home: 'home-outline', work: 'briefcase-outline', other: 'bookmark-outline' };

/** Home and Work first, then the rest. Empty Home and Work rows invite the person to add them, like Grab. */
export const PlaceList = ({ places, onOpen, onAdd }: { places: readonly SavedPlace[] | null; onOpen: (p: SavedPlace) => void; onAdd: (kind: PlaceKind) => void }) => {
  const t = useT();
  if (places === null) return <Note text={t('common.loading')} />;
  const sorted = sortPlaces(places);
  const missing = (['home', 'work'] as const).filter((k) => !places.some((p) => p.kind === k));
  return (
    <View style={{ gap: spacing.lg }}>
      <MenuGroup>
        {sorted.map((p) => <MenuRow key={p.id} icon={placeIcon[p.kind]} label={p.label} detail={p.address !== '' ? p.address : placeKindLabel[p.kind]} onPress={() => onOpen(p)} />)}
        {missing.map((k) => <MenuRow key={k} icon={placeIcon[k]} label={t('place.add', { kind: placeKindLabel[k] })} onPress={() => onAdd(k)} />)}
      </MenuGroup>
      <Button label={t('place.addOther')} variant="secondary" onPress={() => onAdd('other')} />
    </View>
  );
};

/** Add or change one place. The location comes from the phone ("Use where I am now"); the address and note are typed. */
export const PlaceForm = ({ initial, places, locate, onSave, onDelete }: {
  initial: PlaceDraft; places: readonly SavedPlace[];
  locate: () => Promise<{ lat: number; lng: number } | null>;
  onSave: (d: PlaceDraft) => Promise<Result | ResultOf<string>>;
  onDelete?: () => Promise<Result>;
}) => {
  const t = useT();
  const [draft, setDraft] = useState<PlaceDraft>(initial);
  const job = useJob();
  const set = (patch: Partial<PlaceDraft>) => setDraft((d) => ({ ...d, ...patch }));
  const useHere = () => job.run(async () => {
    const here = await locate().catch(() => null);
    if (!here) return { ok: false, message: t('place.err.noGps') };
    set({ location: here });
    return { ok: true };
  });
  const save = () => {
    const problem = placeProblem(draft, places);
    if (problem) { job.setError(t(problem)); return; }
    void job.run(() => onSave(draft), () => job.setInfo(t('place.saved')));
  };
  const remove = async () => {
    if (!onDelete || !(await confirmAction(t('place.deleteAsk'), t('place.deleteBody'), t('place.delete')))) return;
    await job.run(onDelete);
  };
  return (
    <View style={{ gap: spacing.lg }}>
      <View style={{ gap: spacing.sm }}>
        <H3>{t('place.type')}</H3>
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
          {placeKinds.map((k) => <Chip key={k} label={placeKindLabel[k]} selected={k === draft.kind} onPress={() => set({ kind: k, label: draft.label === '' || draft.label === placeKindLabel[draft.kind] ? (k === 'other' ? '' : placeKindLabel[k]) : draft.label })} />)}
        </View>
      </View>
      <TextField label={t('place.name')} value={draft.label} onChangeText={(v) => set({ label: v })} maxLength={40} placeholder={t('place.nameHint')} />
      <TextField label={t('place.address')} value={draft.address} onChangeText={(v) => set({ address: v })} maxLength={200} />
      <TextField label={t('place.note')} value={draft.note} onChangeText={(v) => set({ note: v })} maxLength={200} placeholder={t('place.noteHint')} multiline />
      <Card>
        <H3>{t('place.location')}</H3>
        <Note text={draft.location ? t('place.locationSet') : t('place.locationMissing')} />
        <Button label={t('place.useHere')} variant="secondary" onPress={() => { void useHere(); }} disabled={job.busy} />
      </Card>
      {job.error ? <Note text={job.error} danger /> : null}
      {job.info ? <Note text={job.info} /> : null}
      <Button label={job.busy ? t('common.saving') : t('common.save')} onPress={save} disabled={job.busy} />
      {onDelete ? <Button label={t('place.delete')} variant="secondary" onPress={() => { void remove(); }} disabled={job.busy} /> : null}
    </View>
  );
};

/** Pick where a request is for: here, or one of the saved places. */
export const PlacePicker = ({ places, chosen, onChoose }: { places: readonly SavedPlace[]; chosen: string | null; onChoose: (id: string | null) => void }) => {
  const t = useT();
  return (
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
      <Chip label={t('place.currentLocation')} selected={chosen === null} onPress={() => onChoose(null)} />
      {sortPlaces(places).map((p) => <Chip key={p.id} label={p.label} selected={p.id === chosen} onPress={() => onChoose(p.id)} />)}
    </View>
  );
};

// ----- Safety Centre -----

/**
 * Opens the phone app, the messages app or email. Opened directly: on iPhone canOpenURL answers "no" for tel:/sms: unless the app
 * declares those schemes, which would hide a call that works. A device that cannot (a tablet, a Simulator) gets a plain message.
 */
const openLink = async (url: string, fallback: string, onProblem: (m: string) => void) => {
  try { await Linking.openURL(url); } catch { onProblem(fallback); }
};
/** The SMS link for several people with a prepared text. iPhone and Android separate the text differently. */
const smsLink = (phones: readonly string[], body: string): string => `sms:${phones.join(',')}${Platform.OS === 'ios' ? '&' : '?'}body=${encodeURIComponent(body)}`;

/**
 * SOS: asks first, records the alert for the team, then offers the emergency numbers, a text to the person's emergency contacts
 * and sharing where they are. Calling and texting happen on the phone; nothing is sent without the person pressing it.
 */
export const SosPanel = ({ settings, numbersFailed = false, contacts, name, locate, onRaise }: {
  settings: AccountSettings | null; numbersFailed?: boolean; contacts: readonly EmergencyContact[]; name: string | null;
  locate: () => Promise<{ lat: number; lng: number } | null>;
  onRaise: (here: { lat: number; lng: number } | null) => Promise<ResultOf<string>>;
}) => {
  const t = useT();
  const [raised, setRaised] = useState(false);
  const [here, setHere] = useState<{ lat: number; lng: number } | null>(null);
  const job = useJob();
  const sos = async () => {
    if (!(await confirmAction(t('safety.sos.ask'), t('safety.sos.body'), t('safety.sos.send')))) return;
    await job.run(async () => {
      const at = await locate().catch(() => null);
      setHere(at);
      return onRaise(at);
    }, () => { setRaised(true); job.setInfo(t('safety.sos.sent')); });
  };
  const message = sosMessage(name, here, t);
  const textContacts = () => {
    void openLink(smsLink(contacts.map((c) => dialable(c.phone)), message), t('safety.cannotText'), job.setError);
  };
  return (
    <Card>
      <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('safety.sos.title')}</Text>
      <Note text={t('safety.sos.help')} />
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={t('safety.sos.button')}
        onPress={() => { void sos(); }}
        disabled={job.busy}
        style={({ pressed }) => ({ alignSelf: 'center', width: sizes.sosButton, height: sizes.sosButton, borderRadius: radius.round, backgroundColor: colors.danger, alignItems: 'center', justifyContent: 'center', opacity: job.busy ? 0.5 : pressed ? 0.85 : 1 })}
      >
        <Text style={{ ...nativeText.h1, color: colors.onDanger }}>{t('safety.sos.button')}</Text>
      </Pressable>
      {job.error ? <Note text={job.error} danger /> : null}
      {job.info ? <Note text={job.info} /> : null}
      {settings ? (
        <View style={{ gap: spacing.sm }}>
          <Button label={t('safety.callPolice', { number: settings.policeNumber })} variant={raised ? 'primary' : 'secondary'} onPress={() => { void openLink(`tel:${dialable(settings.policeNumber)}`, t('safety.cannotCall'), job.setError); }} />
          <Button label={t('safety.callAmbulance', { number: settings.ambulanceNumber })} variant="secondary" onPress={() => { void openLink(`tel:${dialable(settings.ambulanceNumber)}`, t('safety.cannotCall'), job.setError); }} />
        </View>
      ) : numbersFailed ? <Note text={t('safety.numbersMissing')} danger /> : null}
      {raised ? (
        <View style={{ gap: spacing.sm }}>
          {contacts.length > 0 ? <Button label={t('safety.textContacts', { n: contacts.length })} onPress={textContacts} /> : <Note text={t('safety.noContacts')} />}
          <Button label={t('safety.shareLocation')} variant="secondary" onPress={() => { void Share.share({ message }); }} />
        </View>
      ) : null}
    </Card>
  );
};

/** The person's emergency contacts: add, change and remove. */
export const EmergencyContactsCard = ({ contacts, max, onSave, onDelete }: {
  contacts: readonly EmergencyContact[] | null; max: number | null;
  onSave: (id: string | null, name: string, phone: string) => Promise<ResultOf<string>>;
  onDelete: (id: string) => Promise<Result>;
}) => {
  const t = useT();
  const [editing, setEditing] = useState<string | 'new' | null>(null);
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const job = useJob();
  const open = (c: EmergencyContact | null) => { setEditing(c ? c.id : 'new'); setName(c?.name ?? ''); setPhone(c?.phone ?? ''); job.setError(null); };
  const save = () => job.run(() => onSave(editing === 'new' ? null : editing, name, phone), () => { setEditing(null); job.setInfo(t('safety.contactSaved')); });
  const remove = async (c: EmergencyContact) => {
    if (!(await confirmAction(t('safety.removeAsk', { name: c.name }), t('safety.removeBody'), t('safety.remove')))) return;
    await job.run(() => onDelete(c.id));
  };
  const full = contacts !== null && max !== null && contacts.length >= max;
  return (
    <Card>
      <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('safety.contacts')}</Text>
      <Note text={t('safety.contactsHelp')} />
      {contacts === null ? <Note text={t('common.loading')} /> : contacts.map((c) => (
        <View key={c.id} style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md, minHeight: minHitArea }}>
          <View style={{ flex: 1 }}>
            <Text style={{ ...nativeText.h3 }}>{c.name}</Text>
            <Text style={{ ...nativeText.caption }}>{c.phone}</Text>
          </View>
          <Button label={t('common.edit')} variant="secondary" onPress={() => open(c)} />
          <Button label={t('safety.remove')} variant="secondary" onPress={() => { void remove(c); }} disabled={job.busy} />
        </View>
      ))}
      {editing !== null ? (
        <View style={{ gap: spacing.sm }}>
          <TextField label={t('safety.contactName')} value={name} onChangeText={setName} maxLength={60} />
          <TextField kind="phone" label={t('safety.contactPhone')} value={phone} onChangeText={setPhone} keyboardType="phone-pad" maxLength={20} placeholder="081 234 5678" />
          <Button label={job.busy ? t('common.saving') : t('common.save')} onPress={() => { void save(); }} disabled={job.busy || name.trim() === '' || phone.trim() === ''} />
          <Button label={t('common.cancel')} variant="secondary" onPress={() => setEditing(null)} />
        </View>
      ) : full ? <Note text={t('safety.contactsFull', { n: max ?? 0 })} /> : <Button label={t('safety.addContact')} variant="secondary" onPress={() => open(null)} />}
      {job.error ? <Note text={job.error} danger /> : null}
      {job.info ? <Note text={job.info} /> : null}
    </Card>
  );
};

/** Safety tips everyone sees in the Safety Centre. */
export const SafetyTips = () => {
  const t = useT();
  return (
    <Card>
      <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('safety.tips')}</Text>
      {SAFETY_TIPS.map((n) => (
        <View key={n} style={{ flexDirection: 'row', gap: spacing.sm }}>
          <AppIcon name="shield-checkmark-outline" color={colors.primaryInk} />
          <Text style={{ ...nativeText.body, flex: 1 }}>{t(`safety.tip.${n}` as 'safety.tip.1')}</Text>
        </View>
      ))}
    </Card>
  );
};
const SAFETY_TIPS = [1, 2, 3, 4] as const;

// ----- Help Centre -----

const FAQ_COUNT = 6;
const faqKeys = Array.from({ length: FAQ_COUNT }, (_, i) => i + 1);

/** Questions and answers (tap to open), how to reach the team, and the message form (moved here from Settings). */
export const HelpCentre = ({ actions, screen, loadSettings, loadBrand }: { actions: PlatformActions; screen: string; loadSettings: () => Promise<ResultOf<AccountSettings>>; loadBrand?: () => Promise<ResultOf<Brand | null>> }) => {
  const t = useT();
  const { data: settings } = useLoaded(loadSettings);
  const { data: brand } = useLoaded(loadBrand ?? null);
  const lineHandle = brand?.lineHandle ?? null;
  const [open, setOpen] = useState<number | null>(null);
  const [kind, setKind] = useState<FeedbackKind>('support');
  const [message, setMessage] = useState('');
  const job = useJob();
  const send = () => job.run(() => actions.sendFeedback(kind, message, screen), () => { setMessage(''); job.setInfo(t('plat.feedback.thanks')); });
  return (
    <View style={{ gap: spacing.lg }}>
      <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('help.faq')}</Text>
      <MenuGroup indent={false}>
        {faqKeys.map((n) => (
          <Pressable key={n} accessibilityRole="button" accessibilityState={{ expanded: open === n }} accessibilityLabel={t(`plat.faq.${n}.q` as 'plat.faq.1.q')} onPress={() => setOpen(open === n ? null : n)}
            style={({ pressed }) => ({ padding: spacing.lg, gap: spacing.sm, backgroundColor: pressed ? colors.surface : colors.background })}>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
              <Text style={{ ...nativeText.h3, flex: 1 }}>{t(`plat.faq.${n}.q` as 'plat.faq.1.q')}</Text>
              <AppIcon name={open === n ? 'chevron-up' : 'chevron-down'} color={colors.textMuted} />
            </View>
            {open === n ? <Text style={{ ...nativeText.bodyMuted }}>{t(`plat.faq.${n}.a` as 'plat.faq.1.a')}</Text> : null}
          </Pressable>
        ))}
      </MenuGroup>

      {settings && (settings.supportPhone || settings.supportEmail) || lineHandle ? (
        <>
          <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('help.contact')}</Text>
          <MenuGroup>
            {settings?.supportPhone ? <MenuRow icon="call-outline" label={t('help.call')} detail={settings.supportPhone} onPress={() => { void openLink(`tel:${dialable(settings.supportPhone ?? '')}`, t('safety.cannotCall'), job.setError); }} /> : null}
            {settings?.supportEmail ? <MenuRow icon="mail-outline" label={t('help.email')} detail={settings.supportEmail} onPress={() => { void openLink(`mailto:${settings.supportEmail ?? ''}`, t('help.cannotEmail'), job.setError); }} /> : null}
            {lineHandle ? <MenuRow icon="chatbubble-ellipses-outline" label={t('help.line')} detail={`@${lineHandle}`} onPress={() => { void openLink(lineChatUrl(lineHandle), t('help.cannotLine'), job.setError); }} /> : null}
          </MenuGroup>
        </>
      ) : null}

      <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('plat.feedback.title')}</Text>
      <Card>
        <ToggleSwitch label={t('plat.feedback.support')} value={kind === 'support'} onValueChange={(v) => setKind(v ? 'support' : 'feedback')} />
        <TextField label={t('plat.feedback.message')} value={message} onChangeText={setMessage} multiline maxLength={2000} />
        {job.error ? <Note text={job.error} danger /> : null}
        {job.info ? <Note text={job.info} /> : null}
        <Button label={job.busy ? t('common.sending') : t('plat.feedback.send')} onPress={() => { void send(); }} disabled={job.busy || message.trim() === ''} />
      </Card>
    </View>
  );
};

/** Loads something once per screen visit, keeping the last good value and the error in plain words. */
export const useLoaded = <T,>(load: (() => Promise<ResultOf<T>>) | null): { data: T | null; error: string | null; reload: () => Promise<void> } => {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const reload = useCallback(async () => {
    if (!load) return;
    const r = await load();
    if (r.ok) { setData(r.data); setError(null); } else setError(r.message);
  }, [load]);
  useEffect(() => { void reload(); }, [reload]);
  return { data, error, reload };
};


// ----- Whole panels the screens drop in (both apps) -----

/** What the account panels need from the server. The apps pass apis.account; tests can pass anything with this shape. */
export type AccountActions = {
  profile: () => Promise<ResultOf<MyProfile>>;
  updateProfile: (d: ProfileDraft) => Promise<Result | ResultOf<null>>;
  places: () => Promise<ResultOf<SavedPlace[]>>;
  savePlace: (d: PlaceDraft) => Promise<ResultOf<string>>;
  deletePlace: (id: string) => Promise<Result | ResultOf<null>>;
  contacts: () => Promise<ResultOf<EmergencyContact[]>>;
  saveContact: (id: string | null, name: string, phone: string) => Promise<ResultOf<string>>;
  deleteContact: (id: string) => Promise<Result | ResultOf<null>>;
  settings: () => Promise<ResultOf<AccountSettings>>;
  raiseSos: (orderId: string | null, here: { lat: number; lng: number } | null) => Promise<ResultOf<string>>;
};
const asResult = (r: Result | ResultOf<unknown>): Result => (r.ok ? { ok: true } : { ok: false, message: r.message });

/** Edit profile: loads the person's details, then the form. */
export const ProfileEditor = ({ actions, onSaved }: { actions: AccountActions; onSaved?: () => void }) => {
  const t = useT();
  const load = useCallback(() => actions.profile(), [actions]);
  const { data, error } = useLoaded(load);
  if (error) return <Note text={error} danger />;
  if (!data) return <Note text={t('common.loading')} />;
  return <ProfileForm profile={data} onSave={async (d) => { const r = asResult(await actions.updateProfile(d)); if (r.ok) onSaved?.(); return r; }} />;
};

const newPlace = (kind: PlaceKind): PlaceDraft => ({ id: null, kind, label: kind === 'other' ? '' : placeKindLabel[kind], address: '', note: '', location: null });

/** Saved Places: the list, and the form for one place in the same screen. */
export const SavedPlacesPanel = ({ actions, locate }: { actions: AccountActions; locate: () => Promise<{ lat: number; lng: number } | null> }) => {
  const t = useT();
  const load = useCallback(() => actions.places(), [actions]);
  const { data, error, reload } = useLoaded(load);
  const [editing, setEditing] = useState<PlaceDraft | null>(null);
  if (editing) {
    const close = () => { setEditing(null); void reload(); };
    return (
      <View style={{ gap: spacing.lg }}>
        <PlaceForm
          key={editing.id ?? `new-${editing.kind}`}
          initial={editing}
          places={data ?? []}
          locate={locate}
          onSave={async (d) => { const r = await actions.savePlace(d); if (r.ok) close(); return r; }}
          onDelete={editing.id ? async () => { const r = asResult(await actions.deletePlace(editing.id ?? '')); if (r.ok) close(); return r; } : undefined}
        />
        <Button label={t('common.cancel')} variant="secondary" onPress={() => setEditing(null)} />
      </View>
    );
  }
  return (
    <View style={{ gap: spacing.lg }}>
      <Note text={t('place.privacy')} />
      {error ? <Note text={error} danger /> : null}
      <PlaceList places={error ? [] : data} onAdd={(k) => setEditing(newPlace(k))} onOpen={(p) => setEditing({ id: p.id, kind: p.kind, label: p.label, address: p.address, note: p.note, location: p.location })} />
    </View>
  );
};

/** The Safety Centre: SOS, emergency contacts and tips. `orderId` links the SOS to an order when opened from one. */
export const SafetyCentre = ({ actions, locate, orderId = null }: { actions: AccountActions; locate: () => Promise<{ lat: number; lng: number } | null>; orderId?: string | null }) => {
  const loadSettings = useCallback(() => actions.settings(), [actions]);
  const loadContacts = useCallback(() => actions.contacts(), [actions]);
  const loadProfile = useCallback(() => actions.profile(), [actions]);
  const settings = useLoaded(loadSettings);
  const contacts = useLoaded(loadContacts);
  const profile = useLoaded(loadProfile);
  return (
    <View style={{ gap: spacing.lg }}>
      <SosPanel settings={settings.data} numbersFailed={settings.error !== null && settings.data === null} contacts={contacts.data ?? []} name={profile.data?.name ?? null} locate={locate} onRaise={(here) => actions.raiseSos(orderId, here)} />
      <EmergencyContactsCard
        contacts={contacts.error ? [] : contacts.data}
        max={settings.data?.maxEmergencyContacts ?? null}
        onSave={async (id, name, phone) => { const r = await actions.saveContact(id, name, phone); if (r.ok) await contacts.reload(); return r; }}
        onDelete={async (id) => { const r = asResult(await actions.deleteContact(id)); if (r.ok) await contacts.reload(); return r; }}
      />
      {contacts.error ? <Note text={contacts.error} danger /> : null}
      <SafetyTips />
    </View>
  );
};
