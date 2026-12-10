import { useRef, useState } from 'react';
import { FlatList, KeyboardAvoidingView, Platform, Text, TextInput, View } from 'react-native';
import { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';
import type { MessageView } from '@lelelolo/types';
import { Button } from './Button';

export type ChatThreadProps = {
  messages: readonly MessageView[];
  myUserId: string | null;
  /** Resolves to an error message, or null when the message was sent. */
  onSend: (text: string) => Promise<string | null>;
  maxLength?: number;
};

const timeOf = (ms: number): string => {
  const d = new Date(ms);
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
};

/** One chat screen for both apps: my messages on the right, theirs on the left, an input at the bottom. */
export const ChatThread = ({ messages, myUserId, onSend, maxLength = 2000 }: ChatThreadProps) => {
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

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <FlatList
        ref={listRef}
        data={messages}
        keyExtractor={(m) => m.id}
        contentContainerStyle={{ padding: spacing.lg, gap: spacing.sm }}
        onContentSizeChange={() => listRef.current?.scrollToEnd({ animated: false })}
        ListEmptyComponent={<Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>No messages yet. Say hello.</Text>}
        renderItem={({ item }) => {
          const mine = item.senderId === myUserId;
          return (
            <View style={{ alignSelf: mine ? 'flex-end' : 'flex-start', maxWidth: '80%', backgroundColor: mine ? colors.primary : colors.surface, borderRadius: radius.md, padding: spacing.md, borderWidth: mine ? 0 : sizes.borderThin, borderColor: colors.border }}>
              <Text style={{ color: mine ? colors.primaryText : colors.text, fontSize: fontSizes.body }}>{item.body}</Text>
              <Text style={{ color: mine ? colors.primaryText : colors.textMuted, fontSize: fontSizes.caption, marginTop: spacing.xs }}>{timeOf(item.createdAtMs)}</Text>
            </View>
          );
        }}
      />
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.caption, paddingHorizontal: spacing.lg }}>{error}</Text> : null}
      <View style={{ flexDirection: 'row', gap: spacing.sm, padding: spacing.lg, alignItems: 'flex-end', borderTopWidth: sizes.borderThin, borderColor: colors.border, backgroundColor: colors.background }}>
        <TextInput
          accessibilityLabel="Message"
          value={text}
          onChangeText={setText}
          multiline
          maxLength={maxLength}
          placeholder="Type a message"
          placeholderTextColor={colors.textMuted}
          style={{ flex: 1, minHeight: minHitArea, maxHeight: sizes.avatar, borderWidth: sizes.borderThin, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, color: colors.text, fontSize: fontSizes.body, backgroundColor: colors.background }}
        />
        <Button label={busy ? 'Sending…' : 'Send'} onPress={send} disabled={busy || text.trim().length === 0} />
      </View>
    </KeyboardAvoidingView>
  );
};
