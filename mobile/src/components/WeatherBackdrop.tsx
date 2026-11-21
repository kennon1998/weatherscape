import { StyleSheet, View } from 'react-native';

import type { WeatherState } from '../api/client';
import { WEATHER } from '../lib/weather';
import { colors, radius, weatherColors } from '../theme';
import { Drift, Grass, Heat, HEIGHT, Lightning, Rain, Sun } from './effects';

const EFFECT: Record<WeatherState, () => React.ReactNode> = {
  clear: () => <Sun />,
  cloudy: () => <Drift cloud />,
  rain: () => <Rain />,
  snow: () => <Rain snow count={22} />,
  thunderstorm: () => (
    <>
      <Rain count={36} />
      <Lightning />
    </>
  ),
  wind: () => <Grass />,
  fog: () => <Drift cloud={false} />,
  extreme_heat: () => (
    <>
      <Sun />
      <Heat />
    </>
  ),
};

/** The room image area from the 2020 prototype: an animated scene for the run's weather. */
export function WeatherBackdrop({ state }: { state: WeatherState }) {
  return (
    <View
      style={[styles.area, { backgroundColor: weatherColors[state] }]}
      accessible
      accessibilityRole="image"
      accessibilityLabel={`Weather: ${WEATHER[state].label}`}
    >
      {EFFECT[state]()}
    </View>
  );
}

const styles = StyleSheet.create({
  area: {
    height: HEIGHT,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.border,
    overflow: 'hidden',
  },
});
