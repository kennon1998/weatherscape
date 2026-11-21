// Stretch: weather alerts. The server decides when to notify; the phone only subscribes.
import Constants from 'expo-constants';
import * as Notifications from 'expo-notifications';

import { api } from '../api/client';
import { currentPlace } from './location';

/** Returns an error message for the player, or null when alerts are on. */
export async function turnAlertsOn(): Promise<string | null> {
  if (!(await Notifications.requestPermissionsAsync()).granted) {
    return 'Notifications are turned off for WeatherScape in your phone settings.';
  }
  const projectId = Constants.expoConfig?.extra?.eas?.projectId as string | undefined;
  if (!projectId) return 'Weather alerts need an installed build of the app.';
  const place = await currentPlace(); // rounded to about 1 km on the phone
  if (!place) return 'Weather alerts need your location to know your weather.';
  const { data: token } = await Notifications.getExpoPushTokenAsync({ projectId });
  await api.registerDevice({
    notify: true,
    expo_push_token: token,
    lat: place.lat,
    lon: place.lon,
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
  });
  return null;
}

export const turnAlertsOff = () => api.registerDevice({ notify: false });
