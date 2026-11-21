// Small preferences in AsyncStorage, shared between screens through the query cache.
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useQuery, useQueryClient } from '@tanstack/react-query';

import type { WeatherState } from '../api/client';

export type Settings = {
  units: 'c' | 'f';
  practiceWeather: WeatherState;
  lastRunId: string;
  narrator: 'on' | 'off';
  alerts: 'on' | 'off';
};

const DEFAULTS: Settings = {
  units: 'c',
  practiceWeather: 'clear',
  lastRunId: '',
  narrator: 'off',
  alerts: 'off',
};

export function useSetting<K extends keyof Settings>(key: K) {
  const qc = useQueryClient();
  const { data } = useQuery({
    queryKey: ['setting', key],
    queryFn: async () => ((await AsyncStorage.getItem(key)) as Settings[K] | null) ?? DEFAULTS[key],
    staleTime: Infinity,
  });
  const set = async (value: Settings[K]) => {
    qc.setQueryData(['setting', key], value);
    await AsyncStorage.setItem(key, value);
  };
  return [data ?? DEFAULTS[key], set] as const;
}

export async function clearSettings() {
  await AsyncStorage.multiRemove(Object.keys(DEFAULTS));
}
