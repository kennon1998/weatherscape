import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import type { Stats } from '../src/api/client';
import { ErrorView } from '../src/components/ErrorView';
import { useStats } from '../src/hooks';
import { WEATHER, WEATHER_STATES } from '../src/lib/weather';
import { colors, font, radius, space } from '../src/theme';

/** The deadliest room in each weather: the row with the most deaths for that weather. */
export function deadliestByWeather(deaths: Stats['deaths']) {
  return WEATHER_STATES.flatMap((w) => {
    const rows = deaths.filter((d) => d.weather_state === w);
    if (rows.length === 0) return [];
    return [rows.reduce((a, b) => (b.deaths > a.deaths ? b : a))];
  });
}

export default function StatsScreen() {
  const stats = useStats();
  if (stats.error) return <ErrorView error={stats.error} onRetry={() => stats.refetch()} />;
  if (!stats.data) return <ActivityIndicator style={styles.loading} color={colors.accent} />;
  const { most_found_ending: top, average_moves_to_win: avg } = stats.data;
  const rows = deadliestByWeather(stats.data.deaths);
  const max = Math.max(1, ...rows.map((r) => r.deaths));

  return (
    <SafeAreaView style={styles.root} edges={['top']}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.title} accessibilityRole="header">
          {"Everyone's stats"}
        </Text>

        <View style={styles.tiles}>
          <View style={styles.tile} accessible>
            <Text style={styles.tileLabel}>Most found ending</Text>
            <Text style={styles.tileValue}>{top ? top.name : '—'}</Text>
            {top && <Text style={styles.muted}>found {top.count} times</Text>}
          </View>
          <View style={styles.tile} accessible>
            <Text style={styles.tileLabel}>Average moves to win</Text>
            <Text style={styles.hero}>{avg ?? '—'}</Text>
          </View>
        </View>

        <Text style={styles.section}>Deadliest room in each weather</Text>
        {rows.length === 0 && <Text style={styles.muted}>Nobody has died yet. Give it time.</Text>}
        {rows.map((r) => (
          <View
            key={r.weather_state}
            style={styles.row}
            accessible
            accessibilityLabel={`${WEATHER[r.weather_state].label}: ${r.room_name}, ${r.deaths} deaths`}
          >
            <Text style={styles.rowLabel}>
              {WEATHER[r.weather_state].icon} {WEATHER[r.weather_state].label} · {r.room_name}
            </Text>
            <View style={styles.barRow}>
              <View style={[styles.bar, { flex: r.deaths / max }]} />
              <View style={{ flex: 1 - r.deaths / max }} />
              <Text style={styles.value}>{r.deaths}</Text>
            </View>
          </View>
        ))}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  loading: { flex: 1 },
  content: { padding: space.lg, gap: space.md },
  title: { color: colors.text, fontSize: font.h2, fontWeight: '800' },
  tiles: { flexDirection: 'row', gap: space.sm },
  tile: {
    flex: 1,
    backgroundColor: colors.panel,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: radius.md,
    padding: space.md,
    gap: space.xs,
  },
  tileLabel: { color: colors.muted, fontSize: font.small },
  tileValue: { color: colors.text, fontSize: font.h3, fontWeight: '700' },
  hero: { color: colors.text, fontSize: font.h1, fontWeight: '800' },
  section: { color: colors.accent, fontSize: font.small, fontWeight: '700', marginTop: space.md },
  row: { gap: space.xs },
  rowLabel: { color: colors.text, fontSize: font.body },
  barRow: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  // Thin bar, square at the baseline, rounded at the data end.
  bar: {
    height: 12,
    backgroundColor: colors.accent,
    borderTopRightRadius: 4,
    borderBottomRightRadius: 4,
  },
  value: { color: colors.muted, fontSize: font.small, minWidth: 24, textAlign: 'right' },
  muted: { color: colors.muted, fontSize: font.small },
});
