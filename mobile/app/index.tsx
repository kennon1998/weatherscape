import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Alert, ScrollView, StyleSheet, Switch, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { OfflineError, type RunCreate, type WeatherState } from '../src/api/client';
import { Button } from '../src/components/Button';
import { ErrorView } from '../src/components/ErrorView';
import { useCreateRun, useGeocode, useRun, useWeather } from '../src/hooks';
import { currentPlace, hasLocationPermission, round2, type Here } from '../src/lib/location';
import { useSetting } from '../src/lib/settings';
import { formatTemp, WEATHER, WEATHER_STATES } from '../src/lib/weather';
import { colors, font, radius, space, TAP } from '../src/theme';

type Mode = 'home' | 'city' | 'practice';

export default function StartScreen() {
  const router = useRouter();
  const [mode, setMode] = useState<Mode>('home');
  const [here, setHere] = useState<Here | null>(null);
  const [units] = useSetting('units');
  const [lastRunId] = useSetting('lastRunId');
  const lastRun = useRun(lastRunId || undefined);
  const weather = useWeather(here && { lat: here.lat, lon: here.lon });
  const createRun = useCreateRun();

  // Only show local weather if the player already allowed location; never ask on launch.
  useEffect(() => {
    hasLocationPermission()
      .then((ok) => (ok ? currentPlace() : null))
      .then(setHere)
      .catch(() => setHere(null));
  }, []);

  const start = (body: RunCreate) =>
    createRun.mutate(body, {
      onSuccess: (data) => router.push(`/play/${data.run.id}`),
      onError: (e) => {
        if (!(e instanceof OfflineError)) Alert.alert('Could not start a run', e.message);
      },
    });

  const useMyLocation = async () => {
    const place = await currentPlace().catch(() => null);
    if (!place) {
      Alert.alert('No location', 'You can pick a city or try practice mode instead.');
      return;
    }
    setHere(place);
    start({ lat: place.lat, lon: place.lon, location_name: place.name ?? null });
  };

  if (createRun.error instanceof OfflineError) {
    return <ErrorView error={createRun.error} onRetry={() => createRun.reset()} />;
  }

  return (
    <SafeAreaView style={styles.root} edges={['top']}>
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <Text style={styles.title} accessibilityRole="header">
          WEATHERSCAPE
        </Text>
        <Text style={styles.pitch}>
          The weather outside decides which paths open, close, or kill you.
        </Text>

        <View style={styles.card} accessible>
          {weather.data ? (
            <Text style={styles.cardText}>
              {WEATHER[weather.data.state].icon} {WEATHER[weather.data.state].label}
              {'  '}
              {formatTemp(weather.data.temperature_c, units)}
              {here?.name ? `  ·  ${here.name}` : ''}
            </Text>
          ) : (
            <Text style={styles.muted}>Use your location to see what the maze is like today.</Text>
          )}
        </View>

        {lastRun.data?.run.status === 'active' && (
          <Button
            label="Continue"
            variant="primary"
            onPress={() => router.push(`/play/${lastRun.data!.run.id}`)}
          />
        )}

        {mode === 'home' && (
          <>
            <Button
              label="Use my location"
              onPress={useMyLocation}
              disabled={createRun.isPending}
            />
            <Text style={styles.muted}>
              Your location is rounded to about 1 km on this phone and only used to check the
              weather.
            </Text>
            <Button label="Pick a city" onPress={() => setMode('city')} />
            <Button label="Practice mode" onPress={() => setMode('practice')} />
          </>
        )}
        {mode === 'city' && <CityPicker onPick={start} onBack={() => setMode('home')} />}
        {mode === 'practice' && <PracticePicker onPick={start} onBack={() => setMode('home')} />}
      </ScrollView>
    </SafeAreaView>
  );
}

function CityPicker({ onPick, onBack }: { onPick: (b: RunCreate) => void; onBack: () => void }) {
  const [text, setText] = useState('');
  const [q, setQ] = useState('');
  const places = useGeocode(q);
  return (
    <View style={styles.group}>
      <TextInput
        value={text}
        onChangeText={setText}
        onSubmitEditing={() => setQ(text.trim())}
        placeholder="City name"
        placeholderTextColor={colors.muted}
        accessibilityLabel="City name"
        returnKeyType="search"
        style={styles.input}
      />
      <Button label="Search" onPress={() => setQ(text.trim())} disabled={text.trim().length < 2} />
      {places.isFetching && <Text style={styles.muted}>Searching…</Text>}
      {places.error && <Text style={styles.muted}>{places.error.message}</Text>}
      {places.data?.length === 0 && <Text style={styles.muted}>No places found.</Text>}
      {places.data?.map((p) => {
        const label = [p.name, p.region, p.country].filter(Boolean).join(', ');
        return (
          <Button
            key={`${p.lat},${p.lon}`}
            label={label}
            onPress={() =>
              onPick({ lat: round2(p.lat), lon: round2(p.lon), location_name: p.name })
            }
          />
        );
      })}
      <Button label="Back" onPress={onBack} />
    </View>
  );
}

function PracticePicker({
  onPick,
  onBack,
}: {
  onPick: (b: RunCreate) => void;
  onBack: () => void;
}) {
  const [preferred] = useSetting('practiceWeather');
  const [picked, setPicked] = useState<WeatherState | null>(null);
  const [tremor, setTremor] = useState(false);
  const weather = picked ?? preferred;
  return (
    <View style={styles.group}>
      <Text style={styles.muted}>Pick any weather to try its paths.</Text>
      <View style={styles.grid}>
        {WEATHER_STATES.map((s) => (
          <View key={s} style={styles.cell}>
            <Button
              label={`${WEATHER[s].icon} ${WEATHER[s].label}`}
              selected={s === weather}
              onPress={() => setPicked(s)}
            />
          </View>
        ))}
      </View>
      <View style={styles.switchRow}>
        <Text style={styles.cardText}>Tremor</Text>
        <Switch value={tremor} onValueChange={setTremor} accessibilityLabel="Tremor" />
      </View>
      <Button
        label="Start practice"
        variant="primary"
        onPress={() => onPick({ weather, tremor })}
      />
      <Button label="Back" onPress={onBack} />
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { padding: space.lg, gap: space.md },
  title: {
    color: colors.accent,
    fontSize: font.h1,
    fontWeight: '900',
    letterSpacing: 2,
    textAlign: 'center',
    marginTop: space.xl,
  },
  pitch: { color: colors.text, fontSize: font.body, textAlign: 'center' },
  card: {
    backgroundColor: colors.panel,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: radius.md,
    padding: space.md,
  },
  cardText: { color: colors.text, fontSize: font.h3 },
  muted: { color: colors.muted, fontSize: font.small },
  group: { gap: space.sm },
  grid: { flexDirection: 'row', flexWrap: 'wrap', marginHorizontal: -space.xs },
  cell: { width: '50%', padding: space.xs },
  switchRow: {
    minHeight: TAP,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  input: {
    minHeight: TAP,
    borderRadius: radius.sm,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.panel,
    color: colors.text,
    fontSize: font.body,
    paddingHorizontal: space.md,
  },
});
