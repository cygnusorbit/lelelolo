import { useEffect, useRef, useState } from 'react';
import { FlatList, Image, KeyboardAvoidingView, Platform, Pressable, Text, TextInput, View } from 'react-native';
import { translate } from '@lelelolo/i18n';
import { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';
import { MAX_CHAT_PHOTOS, type MessageView } from '@lelelolo/types';
import { Button } from './Button';

export type ChatThreadProps = {
  messages: readonly MessageView[];
  myUserId: string | null;
  /** Resolves to an error message, or null when the message was sent. */
  onSend: (text: string) => Promise<string | null>;
  maxLength?: number;
  /** Photo sending. The app owns the camera/gallery, so this package needs no native module. Resolves to a picture's uri, or null when cancelled. */
  pickPhoto?: () => Promise<string | null>;
  /** Sends the picked photos (up to four) with the typed text as the caption. Resolves to an error message, or null when sent. */
  onSendPhotos?: (uris: readonly string[], caption: string) => Promise<string | null>;
  /** When the other person last read the chat (ms). The "Seen" label sits under my last message they have read. */
  seenAtMs?: number | null;
  /** The other person is typing right now. */
  otherTyping?: boolean;
  /** Called with true while I type and false when I stop or send. */
  onTyping?: (typing: boolean) => void;
  /** Turns a stored photo path into a link to load the picture from. */
  photoUrl?: (path: string) => Promise<string | null>;
};

/** A photo bubble: fetches its own short-lived link and shows a quiet placeholder until then. */
const ChatPhoto = ({ path, photoUrl, size }: { path: string; photoUrl?: (path: string) => Promise<string | null>; size: number }) => {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    let alive = true;
    if (photoUrl) void photoUrl(path).then((u) => { if (alive) setUrl(u); });
    return () => { alive = false; };
  }, [path, photoUrl]);
  return url
    ? <Image accessibilityLabel={translate('chat.photoInChat')} source={{ uri: url }} style={{ width: size, height: size, borderRadius: radius.sm }} />
    : <View accessibilityLabel={translate('photo.loading')} style={{ width: size, height: size, borderRadius: radius.sm, backgroundColor: colors.border }} />;
};

const timeOf = (ms: number): string => {
  const d = new Date(ms);
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
};

/** One chat screen for both apps: my messages on the right, theirs on the left, an input at the bottom. */
export const ChatThread = ({ messages, myUserId, onSend, maxLength = 2000, pickPhoto, onSendPhotos, photoUrl, seenAtMs = null, otherTyping = false, onTyping }: ChatThreadProps) => {
  const [text, setText] = useState('');
  const [tray, setTray] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const listRef = useRef<FlatList<MessageView>>(null);

  const canSend = text.trim().length > 0 || tray.length > 0;
  const send = async () => {
    if (busy || !canSend) return;
    setBusy(true); setError(null);
    const problem = tray.length > 0 && onSendPhotos ? await onSendPhotos(tray, text) : await onSend(text);
    setBusy(false);
    if (problem) { setError(problem); return; }
    setText(''); setTray([]); onTyping?.(false);
  };

  const type = (next: string) => { setText(next); onTyping?.(next.length > 0); };

  /** Adds one more picture to the tray (up to four); the tray is sent together with the next Send. */
  const attach = async () => {
    if (busy || !pickPhoto || !onSendPhotos) return;
    if (tray.length >= MAX_CHAT_PHOTOS) { setError(translate('chat.maxPhotos', { n: MAX_CHAT_PHOTOS })); return; }
    setBusy(true); setError(null);
    try {
      const uri = await pickPhoto();
      if (uri) setTray((list) => [...list, uri]);
    } catch {
      setError(translate('chat.photoFailed'));
    } finally {
      setBusy(false);
    }
  };

  const lastMine = [...messages].reverse().find((m) => m.senderId === myUserId)?.id ?? null;

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <FlatList
        ref={listRef}
        data={messages}
        extraData={seenAtMs}
        keyExtractor={(m) => m.id}
        contentContainerStyle={{ padding: spacing.lg, gap: spacing.sm }}
        onContentSizeChange={() => listRef.current?.scrollToEnd({ animated: false })}
        ListFooterComponent={otherTyping ? <Text accessibilityLiveRegion="polite" style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{translate('chat.typing')}</Text> : null}
        ListEmptyComponent={<Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{translate('chat.empty')}</Text>}
        renderItem={({ item }) => {
          const mine = item.senderId === myUserId;
          return (
            <View style={{ alignSelf: mine ? 'flex-end' : 'flex-start', maxWidth: '80%', backgroundColor: mine ? colors.primaryInk : colors.surface, borderRadius: radius.md, padding: spacing.md, borderWidth: mine ? 0 : sizes.borderThin, borderColor: colors.border }}>
              {item.imagePaths.length > 0 ? (
                <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs }}>
                  {item.imagePaths.map((path) => <ChatPhoto key={path} path={path} photoUrl={photoUrl} size={item.imagePaths.length > 1 ? sizes.avatar : sizes.photo} />)}
                </View>
              ) : null}
              {item.body.length > 0 ? <Text style={{ color: mine ? colors.onPrimaryInk : colors.text, fontSize: fontSizes.body }}>{item.body}</Text> : null}
              <Text style={{ color: mine ? colors.onPrimaryInk : colors.textMuted, fontSize: fontSizes.caption, marginTop: spacing.xs }}>
                {item.id === lastMine && seenAtMs !== null && seenAtMs >= item.createdAtMs ? `${timeOf(item.createdAtMs)} · ${translate('chat.seen')}` : timeOf(item.createdAtMs)}
              </Text>
            </View>
          );
        }}
      />
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.caption, paddingHorizontal: spacing.lg }}>{error}</Text> : null}
      {tray.length > 0 ? (
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm, paddingHorizontal: spacing.lg, paddingTop: spacing.sm, alignItems: 'center' }}>
          {tray.map((uri) => (
            <Pressable key={uri} accessibilityRole="button" accessibilityLabel={translate('chat.removePhoto')} onPress={() => setTray((list) => list.filter((u) => u !== uri))} hitSlop={spacing.sm}>
              <Image source={{ uri }} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.sm }} />
              <Text style={{ position: 'absolute', top: 0, right: spacing.xs, color: colors.onPrimaryInk, fontSize: fontSizes.body, fontWeight: '700' }}>✕</Text>
            </Pressable>
          ))}
          <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{translate('chat.addedPhotos', { n: tray.length, max: MAX_CHAT_PHOTOS })}</Text>
        </View>
      ) : null}
      <View style={{ flexDirection: 'row', gap: spacing.sm, padding: spacing.lg, alignItems: 'flex-end', borderTopWidth: sizes.borderThin, borderColor: colors.border, backgroundColor: colors.background }}>
        {pickPhoto && onSendPhotos ? <Button label={translate('chat.photo')} variant="secondary" onPress={attach} disabled={busy} /> : null}
        <TextInput
          accessibilityLabel={translate('chat.message')}
          value={text}
          onChangeText={type}
          multiline
          maxLength={maxLength}
          placeholder={translate('chat.typeMessage')}
          placeholderTextColor={colors.textMuted}
          style={{ flex: 1, minHeight: minHitArea, maxHeight: sizes.avatar, borderWidth: sizes.borderThin, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, color: colors.text, fontSize: fontSizes.body, backgroundColor: colors.background }}
        />
        <Button label={busy ? translate('common.sending') : translate('common.send')} onPress={send} disabled={busy || !canSend} />
      </View>
    </KeyboardAvoidingView>
  );
};
