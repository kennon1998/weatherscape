// Server state for the screens. The API decides everything; these hooks only fetch and cache.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api, type RunCreate, type RunWithRoom, type WeatherState } from '../api/client';
import { useSetting } from '../lib/settings';

export const useMeta = () =>
  useQuery({ queryKey: ['meta'], queryFn: api.meta, staleTime: Infinity });

export const useWeather = (
  where: { lat: number; lon: number } | { weather: WeatherState } | null,
) =>
  useQuery({
    queryKey: ['weather', where],
    queryFn: () => api.weather(where!),
    enabled: where !== null,
    staleTime: 10 * 60_000, // the API caches for 10 minutes too
  });

export const useGeocode = (q: string) =>
  useQuery({ queryKey: ['geocode', q], queryFn: () => api.geocode(q), enabled: q.length >= 2 });

export const useRun = (runId: string | undefined) =>
  useQuery({ queryKey: ['run', runId], queryFn: () => api.getRun(runId!), enabled: !!runId });

export const useEndings = () => useQuery({ queryKey: ['endings'], queryFn: api.endings });

export function useCreateRun() {
  const qc = useQueryClient();
  const [, setLastRunId] = useSetting('lastRunId');
  return useMutation({
    mutationFn: (body: RunCreate) => api.createRun(body),
    onSuccess: async (data) => {
      qc.setQueryData(['run', data.run.id], data);
      await setLastRunId(data.run.id);
    },
  });
}

export function useChoose(runId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (choiceId: string) => api.choose(runId, choiceId),
    onSuccess: (result) => {
      qc.setQueryData<RunWithRoom>(['run', runId], { run: result.run, room: result.room });
      if (result.outcome === 'win') qc.invalidateQueries({ queryKey: ['endings'] });
    },
  });
}

export function useRestart(runId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api.restart(runId),
    onSuccess: (data) => qc.setQueryData(['run', runId], data),
  });
}
