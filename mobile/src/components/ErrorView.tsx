import { StyleSheet, Text, View } from 'react-native';

import { OfflineError } from '../api/client';
import { colors, font, space } from '../theme';
import { Button } from './Button';

/** A failed request with a Retry button. Offline gets the in-character message. */
export function ErrorView({ error, onRetry }: { error: Error; onRetry: () => void }) {
  const offline = error instanceof OfflineError;
  return (
    <View style={styles.root}>
      <Text style={styles.title} accessibilityRole="header">
        {offline ? "📞 The Master's line is down" : 'Something went wrong'}
      </Text>
      <Text style={styles.body}>
        {offline ? 'Check your connection and try again.' : error.message}
      </Text>
      <Button label="Retry" variant="primary" onPress={onRetry} />
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, justifyContent: 'center', gap: space.md, padding: space.lg },
  title: { color: colors.text, fontSize: font.h2, fontWeight: '800', textAlign: 'center' },
  body: { color: colors.muted, fontSize: font.body, textAlign: 'center' },
});
