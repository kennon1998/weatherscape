// Typed wrapper around the WeatherScape REST API. Every request carries the install's device id.
import { getDeviceId } from '../lib/device';
import type { components } from './types';

type Schemas = components['schemas'];
export type Run = Schemas['RunOut'];
export type Room = Schemas['RoomOut'];
export type RunWithRoom = Schemas['RunWithRoom'];
export type ChooseResult = Schemas['ChooseOut'];
export type RunCreate = Schemas['RunCreate'];
export type Weather = Schemas['WeatherOut'];
export type WeatherState = Weather['state'];
export type Place = Schemas['Place'];
export type Ending = Schemas['EndingOut'];
export type Meta = Schemas['Meta'];
export type Stats = Schemas['Stats'];
export type DeviceIn = Schemas['DeviceIn'];

export const API_URL = process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000';
const TIMEOUT_MS = 10_000;

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

/** The API could not be reached at all (no network, server down, timeout). */
export class OfflineError extends Error {
  constructor() {
    super("The Master's line is down.");
  }
}

async function request<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  let res: Response;
  try {
    res = await fetch(`${API_URL}/api/v1${path}`, {
      method,
      headers: { 'Content-Type': 'application/json', 'X-Device-Id': await getDeviceId() },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });
  } catch {
    throw new OfflineError();
  } finally {
    clearTimeout(timer);
  }
  if (!res.ok) {
    const detail = await res
      .json()
      .then((j: { detail?: unknown }) => (typeof j.detail === 'string' ? j.detail : null))
      .catch(() => null);
    throw new ApiError(res.status, detail ?? `Request failed (${res.status})`);
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

const query = (params: Record<string, string | number>) =>
  Object.entries(params)
    .map(([k, v]) => `${k}=${encodeURIComponent(v)}`)
    .join('&');

export const api = {
  meta: () => request<Meta>('/meta'),
  weather: (params: { lat: number; lon: number } | { weather: WeatherState }) =>
    request<Weather>(`/weather?${query(params)}`),
  geocode: (q: string) => request<Place[]>(`/geocode?${query({ q })}`),
  createRun: (body: RunCreate) => request<RunWithRoom>('/runs', 'POST', body),
  getRun: (id: string, narrate = false) =>
    request<RunWithRoom>(`/runs/${id}${narrate ? '?narrate=true' : ''}`),
  choose: (id: string, choiceId: string) =>
    request<ChooseResult>(`/runs/${id}/choose`, 'POST', { choice_id: choiceId }),
  restart: (id: string) => request<RunWithRoom>(`/runs/${id}/restart`, 'POST'),
  endings: () => request<Ending[]>('/endings'),
  deleteMyData: () => request<void>('/devices/me', 'DELETE'),
  stats: () => request<Stats>('/stats'),
  registerDevice: (body: DeviceIn) => request<void>('/devices', 'POST', body),
};
