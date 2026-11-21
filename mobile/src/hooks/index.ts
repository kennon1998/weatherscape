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

/** A run and its room. With the narrator setting on, the room text comes from the AI narrator. */
export function useRun(runId: string | undefined) {
  const [narrator] = useSetting('narrator');
  return useQuery({
    queryKey: ['run', runId],
    queryFn: () => api.getRun(runId!, narrator === 'on'),
    enabled: !!runId,
  });
}

export const useEndings = () => useQuery({ queryKey: ['endings'], queryFn: api.endings });

export const useStats = () => useQuery({ queryKey: ['stats'], queryFn: api.stats });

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
  const [narrator] = useSetting('narrator');
  return useMutation({
    mutationFn: (choiceId: string) => api.choose(runId, choiceId),
    onSuccess: (result) => {
      qc.setQueryData<RunWithRoom>(['run', runId], { run: result.run, room: result.room });
      // Show the plain text at once, then swap in the narrated version when it arrives.
      if (narrator === 'on') qc.invalidateQueries({ queryKey: ['run', runId] });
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
