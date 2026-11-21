import { useRouter } from 'expo-router';
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Button } from '../src/components/Button';
import { ErrorView } from '../src/components/ErrorView';
import { useEndings, useMeta } from '../src/hooks';
import { ENDING_HINTS } from '../src/lib/weather';
import { colors, font, radius, space } from '../src/theme';

export default function EndingsScreen() {
  const endings = useEndings();
  const router = useRouter();
  const showStats = useMeta().data?.features.stats;
  if (endings.error) return <ErrorView error={endings.error} onRetry={() => endings.refetch()} />;
  if (!endings.data) return <ActivityIndicator style={styles.loading} color={colors.accent} />;
  const found = endings.data.filter((e) => e.found_at).length;

  return (
    <SafeAreaView style={styles.root} edges={['top']}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.title} accessibilityRole="header">
          Endings
        </Text>
        <Text style={styles.muted}>
          {found} of {endings.data.length} found
        </Text>
        {endings.data.map((e) => (
          <View
            key={e.key}
            style={[styles.card, e.found_at ? styles.found : null]}
            accessible
            accessibilityLabel={
              e.found_at ? `${e.name}, found` : `Locked ending. Hint: ${ENDING_HINTS[e.key] ?? ''}`
            }
          >
            {e.found_at ? (
              <>
                <Text style={styles.name}>🏆 {e.name}</Text>
                <Text style={styles.muted}>Found {new Date(e.found_at).toLocaleDateString()}</Text>
              </>
            ) : (
              <>
                <Text style={styles.name}>🔒 Locked</Text>
                <Text style={styles.muted}>{ENDING_HINTS[e.key]}</Text>
              </>
            )}
          </View>
        ))}
        {showStats && <Button label="Everyone's stats" onPress={() => router.push('/stats')} />}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  loading: { flex: 1 },
  content: { padding: space.lg, gap: space.md },
  title: { color: colors.text, fontSize: font.h2, fontWeight: '800' },
  card: {
    backgroundColor: colors.panel,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: radius.md,
    padding: space.md,
    gap: space.xs,
  },
  found: { borderColor: colors.gold, backgroundColor: colors.goldBg },
  name: { color: colors.text, fontSize: font.h3, fontWeight: '700' },
  muted: { color: colors.muted, fontSize: font.small },
});
