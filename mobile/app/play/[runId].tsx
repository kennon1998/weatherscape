import * as Haptics from 'expo-haptics';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import type { ChooseResult } from '../../src/api/client';
import { ChoiceList } from '../../src/components/ChoiceList';
import { CommandInput } from '../../src/components/CommandInput';
import { Shake } from '../../src/components/effects';
import { ErrorView } from '../../src/components/ErrorView';
import { OutcomeSheet } from '../../src/components/OutcomeSheet';
import { RoomCard } from '../../src/components/RoomCard';
import { StatusBar } from '../../src/components/StatusBar';
import { WeatherBackdrop } from '../../src/components/WeatherBackdrop';
import { useChoose, useMeta, useRestart, useRun } from '../../src/hooks';
import { colors, font, radius, space } from '../../src/theme';

const TOAST_MS = 3500;

export default function RoomScreen() {
  const { runId } = useLocalSearchParams<{ runId: string }>();
  const router = useRouter();
  const run = useRun(runId);
  const meta = useMeta();
  const choose = useChoose(runId);
  const restart = useRestart(runId);
  const [sheet, setSheet] = useState<ChooseResult | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), TOAST_MS);
    return () => clearTimeout(t);
  }, [toast]);

  if (run.error) return <ErrorView error={run.error} onRetry={() => run.refetch()} />;
  if (!run.data) return <ActivityIndicator style={styles.loading} color={colors.accent} />;
  const { room } = run.data;
  const busy = choose.isPending || restart.isPending;

  const onChoose = (choiceId: string) =>
    choose.mutate(choiceId, {
      onSuccess: (result) => {
        if (result.outcome === 'death') {
          Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy);
          setSheet(result);
        } else if (result.outcome === 'win') {
          Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
          setSheet(result);
        } else if (result.outcome === 'restart') {
          setSheet(result);
        } else {
          setToast(result.message ?? null); // move (optional message), nothing, blocked
        }
      },
      onError: (e) => setToast(e.message),
    });

  return (
    <SafeAreaView style={styles.root} edges={['top']}>
      <ScrollView keyboardShouldPersistTaps="handled">
        <Shake active={run.data.run.tremor} key={room.id}>
          <View style={styles.content}>
            <WeatherBackdrop state={run.data.run.weather_state} />
            <StatusBar run={run.data.run} />
            <RoomCard key={`${room.id}:${room.description}`} room={room} />
            {run.data.run.status === 'won' ? (
              <Text style={styles.toast}>This run is over. Start a new one from the Play tab.</Text>
            ) : (
              <ChoiceList choices={room.choices} onChoose={onChoose} disabled={busy} />
            )}
          </View>
        </Shake>
      </ScrollView>
      <View style={styles.bottom}>
        {toast && (
          <Text style={styles.toast} accessibilityLiveRegion="polite">
            {toast}
          </Text>
        )}
        <CommandInput
          choiceCount={room.choices.length}
          onChoose={(i) => onChoose(room.choices[i].id)}
          disabled={busy || run.data.run.status === 'won'}
        />
      </View>
      <OutcomeSheet
        result={sheet}
        endingName={sheet?.ending ? meta.data?.endings[sheet.ending] : undefined}
        onClose={() => setSheet(null)}
        onSeeEndings={() => {
          setSheet(null);
          router.push('/endings');
        }}
        onPlayAgain={() => restart.mutate(undefined, { onSuccess: () => setSheet(null) })}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  loading: { flex: 1 },
  content: { padding: space.md, gap: space.md },
  bottom: { padding: space.md, gap: space.sm, borderTopWidth: 1, borderTopColor: colors.border },
  toast: {
    color: colors.text,
    backgroundColor: colors.panel,
    borderRadius: radius.sm,
    padding: space.sm,
    fontSize: font.small,
  },
});
