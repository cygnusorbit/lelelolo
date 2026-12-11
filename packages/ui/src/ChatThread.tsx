import { useEffect, useRef, useState } from 'react';
import { FlatList, Image, KeyboardAvoidingView, Platform, Text, TextInput, View } from 'react-native';
import { translate } from '@lelelolo/i18n';
import { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';
import type { MessageView } from '@lelelolo/types';
import { Button } from './Button';

export type ChatThreadProps = {
  messages: readonly MessageView[];
  myUserId: string | null;
  /** Resolves to an error message, or null when the message was sent. */
  onSend: (text: string) => Promise<string | null>;
  maxLength?: number;
  /** Photo sending. The app owns the camera/gallery, so this package needs no native module. Resolves to a picture's uri, or null when cancelled. */
  pickPhoto?: () => Promise<string | null>;
  /** Resolves to an error message, or null when the photo was sent. */
  onSendPhoto?: (uri: string) => Promise<string | null>;
  /** Turns a stored photo path into a link to load the picture from. */
  photoUrl?: (path: string) => Promise<string | null>;
};

/** A photo bubble: fetches its own short-lived link and shows a quiet placeholder until then. */
const ChatPhoto = ({ path, photoUrl }: { path: string; photoUrl?: (path: string) => Promise<string | null> }) => {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    let alive = true;
    if (photoUrl) void photoUrl(path).then((u) => { if (alive) setUrl(u); });
    return () => { alive = false; };
  }, [path, photoUrl]);
  return url
    ? <Image accessibilityLabel={translate('chat.photoInChat')} source={{ uri: url }} style={{ width: sizes.photo, height: sizes.photo, borderRadius: radius.sm }} />
    : <View accessibilityLabel={translate('photo.loading')} style={{ width: sizes.photo, height: sizes.photo, borderRadius: radius.sm, backgroundColor: colors.border }} />;
};

const timeOf = (ms: number): string => {
  const d = new Date(ms);
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
};

/** One chat screen for both apps: my messages on the right, theirs on the left, an input at the bottom. */
export const ChatThread = ({ messages, myUserId, onSend, maxLength = 2000, pickPhoto, onSendPhoto, photoUrl }: ChatThreadProps) => {
  const [text, setText] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const listRef = useRef<FlatList<MessageView>>(null);

  const send = async () => {
    if (busy || text.trim().length === 0) return;
    setBusy(true); setError(null);
    const problem = await onSend(text);
    setBusy(false);
    if (problem) setError(problem); else setText('');
  };

  const attach = async () => {
    if (busy || !pickPhoto || !onSendPhoto) return;
    setBusy(true); setError(null);
    try {
      const uri = await pickPhoto();
      const problem = uri ? await onSendPhoto(uri) : null;
      if (problem) setError(problem);
    } catch {
      setError(translate('chat.photoFailed'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <FlatList
        ref={listRef}
        data={messages}
        keyExtractor={(m) => m.id}
        contentContainerStyle={{ padding: spacing.lg, gap: spacing.sm }}
        onContentSizeChange={() => listRef.current?.scrollToEnd({ animated: false })}
        ListEmptyComponent={<Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{translate('chat.empty')}</Text>}
        renderItem={({ item }) => {
          const mine = item.senderId === myUserId;
          return (
            <View style={{ alignSelf: mine ? 'flex-end' : 'flex-start', maxWidth: '80%', backgroundColor: mine ? colors.primaryInk : colors.surface, borderRadius: radius.md, padding: spacing.md, borderWidth: mine ? 0 : sizes.borderThin, borderColor: colors.border }}>
              {item.imagePath ? <ChatPhoto path={item.imagePath} photoUrl={photoUrl} /> : null}
              {item.body.length > 0 ? <Text style={{ color: mine ? colors.onPrimaryInk : colors.text, fontSize: fontSizes.body }}>{item.body}</Text> : null}
              <Text style={{ color: mine ? colors.onPrimaryInk : colors.textMuted, fontSize: fontSizes.caption, marginTop: spacing.xs }}>{timeOf(item.createdAtMs)}</Text>
            </View>
          );
        }}
      />
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.caption, paddingHorizontal: spacing.lg }}>{error}</Text> : null}
      <View style={{ flexDirection: 'row', gap: spacing.sm, padding: spacing.lg, alignItems: 'flex-end', borderTopWidth: sizes.borderThin, borderColor: colors.border, backgroundColor: colors.background }}>
        {pickPhoto && onSendPhoto ? <Button label={translate('chat.photo')} variant="secondary" onPress={attach} disabled={busy} /> : null}
        <TextInput
          accessibilityLabel={translate('chat.message')}
          value={text}
          onChangeText={setText}
          multiline
          maxLength={maxLength}
          placeholder={translate('chat.typeMessage')}
          placeholderTextColor={colors.textMuted}
          style={{ flex: 1, minHeight: minHitArea, maxHeight: sizes.avatar, borderWidth: sizes.borderThin, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, color: colors.text, fontSize: fontSizes.body, backgroundColor: colors.background }}
        />
        <Button label={busy ? translate('common.sending') : translate('common.send')} onPress={send} disabled={busy || text.trim().length === 0} />
      </View>
    </KeyboardAvoidingView>
  );
};
