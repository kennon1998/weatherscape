import type { WeatherState } from './api/client';

// Single source for colors and sizes; screens never use literal values.
export const colors = {
  bg: '#0b0d12',
  panel: '#161a23',
  border: '#2a3040',
  text: '#eef0f5',
  muted: '#9aa3b5',
  accent: '#ff8a1f',
  onAccent: '#1a0e00',
  danger: '#e5484d',
  dangerBg: '#2a1012',
  gold: '#f5c542',
  goldBg: '#2a2410',
  scrim: 'rgba(0,0,0,0.6)',
};

export const effectColors = {
  rain: 'rgba(150,190,255,0.7)',
  snow: 'rgba(255,255,255,0.9)',
  flash: '#ffffff',
  fog: 'rgba(200,205,215,0.18)',
  cloud: 'rgba(170,180,200,0.35)',
  sun: '#ffc93c',
  sunGlow: 'rgba(255,201,60,0.25)',
  heat: 'rgba(255,120,40,1)',
  grass: '#4f8a4b',
};

/** Backdrop tint per weather, under the animated effect. */
export const weatherColors: Record<WeatherState, string> = {
  clear: '#2b2410',
  cloudy: '#1d222c',
  rain: '#0f1d2c',
  snow: '#1f2a36',
  thunderstorm: '#1a1430',
  wind: '#132320',
  fog: '#22252b',
  extreme_heat: '#2e160c',
};

export const space = { xs: 4, sm: 8, md: 16, lg: 24, xl: 32 };
export const radius = { sm: 12, md: 20 };
export const font = { small: 14, body: 16, h3: 18, h2: 22, h1: 40 };
/** Minimum tap target (accessibility). */
export const TAP = 48;
