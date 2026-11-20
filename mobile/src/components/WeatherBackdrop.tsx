import { StyleSheet, Text, View } from 'react-native';

import type { WeatherState } from '../api/client';
import { WEATHER } from '../lib/weather';
import { colors, font, radius, weatherColors } from '../theme';

/** The room image area. A tinted panel for now; animated effects come in milestone 6. */
export function WeatherBackdrop({ state }: { state: WeatherState }) {
  return (
    <View
      style={[styles.area, { backgroundColor: weatherColors[state] }]}
      accessibilityRole="image"
      accessibilityLabel={`Weather: ${WEATHER[state].label}`}
    >
      <Text style={styles.icon}>{WEATHER[state].icon}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  area: {
    height: 140,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
  icon: { fontSize: font.h1 * 1.5 },
});
