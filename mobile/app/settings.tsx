import { useQueryClient } from '@tanstack/react-query';
import { Alert, Linking, ScrollView, StyleSheet, Switch, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api } from '../src/api/client';
import { Button } from '../src/components/Button';
import { useMeta } from '../src/hooks';
import { turnAlertsOff, turnAlertsOn } from '../src/lib/alerts';
import { resetDeviceId } from '../src/lib/device';
import { clearSettings, useSetting } from '../src/lib/settings';
import { WEATHER, WEATHER_STATES } from '../src/lib/weather';
import { colors, font, space, TAP } from '../src/theme';

const REPO_URL = 'https://github.com/kennon1998/weatherscape';

export default function SettingsScreen() {
  const qc = useQueryClient();
  const [units, setUnits] = useSetting('units');
  const [practice, setPractice] = useSetting('practiceWeather');
  const [narrator, setNarrator] = useSetting('narrator');
  const [alerts, setAlerts] = useSetting('alerts');
  const features = useMeta().data?.features;

  const toggleAlerts = async (on: boolean) => {
    try {
      const problem = on ? await turnAlertsOn() : (await turnAlertsOff(), null);
      if (problem) return Alert.alert('Weather alerts', problem);
      await setAlerts(on ? 'on' : 'off');
    } catch (e) {
      Alert.alert('Weather alerts', (e as Error).message);
    }
  };

  const deleteMyData = () =>
    Alert.alert('Delete my data?', 'This removes every run and ending for this phone.', [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: async () => {
          try {
            await api.deleteMyData();
            await resetDeviceId();
            await clearSettings();
            qc.clear();
            Alert.alert('Done', 'Your data is gone. The Master has forgotten you.');
          } catch (e) {
            Alert.alert('Could not delete', (e as Error).message);
          }
        },
      },
    ]);

  return (
    <SafeAreaView style={styles.root} edges={['top']}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.title} accessibilityRole="header">
          Settings
        </Text>

        <Text style={styles.section}>Temperature</Text>
        <View style={styles.row}>
          <View style={styles.flex}>
            <Button
              label="°C"
              selected={units === 'c'}
              onPress={() => setUnits('c')}
              accessibilityLabel="Celsius"
            />
          </View>
          <View style={styles.flex}>
            <Button
              label="°F"
              selected={units === 'f'}
              onPress={() => setUnits('f')}
              accessibilityLabel="Fahrenheit"
            />
          </View>
        </View>

        <Text style={styles.section}>Practice mode default</Text>
        <View style={styles.grid}>
          {WEATHER_STATES.map((s) => (
            <View key={s} style={styles.cell}>
              <Button
                label={`${WEATHER[s].icon} ${WEATHER[s].label}`}
                selected={practice === s}
                onPress={() => setPractice(s)}
              />
            </View>
          ))}
        </View>

        {(features?.narrator || features?.notifications) && (
          <Text style={styles.section}>Extras</Text>
        )}
        {features?.narrator && (
          <View style={styles.switchRow}>
            <View style={styles.flex}>
              <Text style={styles.body}>AI narrator</Text>
              <Text style={styles.muted}>Retells each room in the mood of the weather.</Text>
            </View>
            <Switch
              value={narrator === 'on'}
              onValueChange={(on) => setNarrator(on ? 'on' : 'off')}
              accessibilityLabel="AI narrator"
            />
          </View>
        )}
        {features?.notifications && (
          <View style={styles.switchRow}>
            <View style={styles.flex}>
              <Text style={styles.body}>Weather alerts</Text>
              <Text style={styles.muted}>
                At most one a day when the weather opens new paths. Never at night.
              </Text>
            </View>
            <Switch
              value={alerts === 'on'}
              onValueChange={toggleAlerts}
              accessibilityLabel="Weather alerts"
            />
          </View>
        )}

        <Text style={styles.section}>Your data</Text>
        <Button label="Delete my data" onPress={deleteMyData} />

        <Text style={styles.section}>About</Text>
        <Text style={styles.body}>
          <Text style={styles.bold}>School project.</Text> WeatherScape began in Spring 2020 as my
          course project for CMPS 453 Software Engineering at the University of Louisiana at
          Lafayette, where I designed the concept and wrote the game code. This repository is a 2026
          ground up rebuild, written from scratch from my original room data, prototypes and design
          notes.
        </Text>
        <Text style={styles.body}>Weather data by Open-Meteo.com.</Text>
        <Button label="Source code on GitHub" onPress={() => Linking.openURL(REPO_URL)} />
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { padding: space.lg, gap: space.sm },
  title: { color: colors.text, fontSize: font.h2, fontWeight: '800' },
  section: { color: colors.accent, fontSize: font.small, fontWeight: '700', marginTop: space.md },
  row: { flexDirection: 'row', gap: space.sm },
  flex: { flex: 1 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', marginHorizontal: -space.xs },
  cell: { width: '50%', padding: space.xs },
  body: { color: colors.text, fontSize: font.body, lineHeight: 24 },
  bold: { fontWeight: '800' },
  muted: { color: colors.muted, fontSize: font.small },
  switchRow: { minHeight: TAP, flexDirection: 'row', alignItems: 'center', gap: space.md },
});
