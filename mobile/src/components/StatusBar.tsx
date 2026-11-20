import { StyleSheet, Text, View } from 'react-native';

import type { Run } from '../api/client';
import { WEATHER } from '../lib/weather';
import { colors, font, radius, space } from '../theme';

/** Weather chip, moves and deaths for the current run. */
export function StatusBar({ run }: { run: Run }) {
  const w = WEATHER[run.weather_state];
  return (
    <View style={styles.row} accessibilityRole="summary">
      <Text style={styles.chip}>
        {w.icon} {w.label}
        {run.tremor ? ' · Tremor' : ''}
        {run.weather_source === 'practice' ? ' · Practice' : ''}
      </Text>
      <Text style={styles.stat}>Moves {run.moves}</Text>
      <Text style={styles.stat}>Deaths {run.deaths}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: space.md, flexWrap: 'wrap' },
  chip: {
    color: colors.text,
    backgroundColor: colors.panel,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: radius.sm,
    paddingHorizontal: space.sm,
    paddingVertical: space.xs,
    fontSize: font.small,
  },
  stat: { color: colors.muted, fontSize: font.small },
});
