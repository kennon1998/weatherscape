import type { WeatherState } from '../api/client';

export const WEATHER: Record<WeatherState, { label: string; icon: string }> = {
  clear: { label: 'Clear', icon: '☀️' },
  cloudy: { label: 'Cloudy', icon: '☁️' },
  rain: { label: 'Rain', icon: '🌧️' },
  snow: { label: 'Snow', icon: '❄️' },
  thunderstorm: { label: 'Thunderstorm', icon: '⛈️' },
  wind: { label: 'Wind', icon: '🌬️' },
  fog: { label: 'Fog', icon: '🌫️' },
  extreme_heat: { label: 'Extreme heat', icon: '🔥' },
};

export const WEATHER_STATES = Object.keys(WEATHER) as WeatherState[];

export function formatTemp(celsius: number | null | undefined, units: 'c' | 'f'): string {
  if (celsius == null) return '';
  return units === 'f' ? `${Math.round((celsius * 9) / 5 + 32)}°F` : `${Math.round(celsius)}°C`;
}

/** Shown on locked endings. Hints point at a place and a weather, never the full route. */
export const ENDING_HINTS: Record<string, string> = {
  troll: 'Something happens on the bridge when the sky is perfectly clear.',
  shrek: 'The movie theatre shows something special on a gray, cloudy day.',
  gods: 'The gods only listen when it rains.',
  revenant: 'The movie theatre plays a colder film when it snows.',
  weather_machine: 'The generator in the Underworks is waiting for a thunderstorm.',
  true_exit: 'The real way out is a long trip through the Drowned Wing. Go when the sky is calm.',
  throne: 'The throne only accepts a gloomy ruler.',
};
