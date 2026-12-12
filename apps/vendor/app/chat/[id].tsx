import { useLocalSearchParams } from 'expo-router';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { ChatThread } from '@lelelolo/ui';
import { choosePhoto } from '../../src/state/device';
import { useChat } from '../../src/state/AuthProvider';

export default function Chat() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { messages, send, sendPhotos, photoUrl, error, userId, seenAtMs, otherTyping, typing } = useChat(id);
  return (
    <View style={{ flex: 1, backgroundColor: colors.background }}>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body, padding: spacing.lg }}>{error}</Text> : null}
      <ChatThread messages={messages} myUserId={userId} onSend={send} pickPhoto={choosePhoto} onSendPhotos={sendPhotos} photoUrl={photoUrl} seenAtMs={seenAtMs} otherTyping={otherTyping} onTyping={typing} />
    </View>
  );
}
