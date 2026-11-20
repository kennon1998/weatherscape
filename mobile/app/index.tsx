import { StyleSheet, Text, View } from 'react-native';

import { colors, font, space } from '../src/theme';

export default function StartScreen() {
  return (
    <View style={styles.root}>
      <Text style={styles.title} accessibilityRole="header">
        WEATHERSCAPE
      </Text>
      <Text style={styles.pitch}>
        The weather outside decides which paths open, close, or kill you.
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: space.lg },
  title: { color: colors.accent, fontSize: font.h1, fontWeight: '900', letterSpacing: 2 },
  pitch: { color: colors.text, fontSize: font.body, marginTop: space.md, textAlign: 'center' },
});
