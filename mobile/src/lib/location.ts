import * as Location from 'expo-location';

/** 2 decimals is about 1 km. Coordinates are rounded here, before they ever leave the phone. */
export const round2 = (n: number) => Math.round(n * 100) / 100;

export type Here = { lat: number; lon: number; name?: string };

export async function hasLocationPermission(): Promise<boolean> {
  return (await Location.getForegroundPermissionsAsync()).granted;
}

/** Asks for permission if needed. Returns null if the player says no. */
export async function currentPlace(): Promise<Here | null> {
  if (!(await Location.requestForegroundPermissionsAsync()).granted) return null;
  const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Low });
  const lat = round2(pos.coords.latitude);
  const lon = round2(pos.coords.longitude);
  try {
    const [place] = await Location.reverseGeocodeAsync({ latitude: lat, longitude: lon });
    return { lat, lon, name: place?.city ?? place?.subregion ?? undefined };
  } catch {
    return { lat, lon }; // the room text falls back to "your area"
  }
}
