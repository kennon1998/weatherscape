// A random id per install, kept in the OS keychain. No accounts: runs and endings hang off this id.
import * as Crypto from 'expo-crypto';
import * as SecureStore from 'expo-secure-store';

const KEY = 'device_id';
let pending: Promise<string> | null = null;

export function getDeviceId(): Promise<string> {
  // One shared promise so parallel first requests can't create two different ids.
  pending ??= (async () => {
    const stored = await SecureStore.getItemAsync(KEY);
    if (stored) return stored;
    const id = Crypto.randomUUID();
    await SecureStore.setItemAsync(KEY, id);
    return id;
  })();
  return pending;
}

export async function resetDeviceId(): Promise<void> {
  pending = null;
  await SecureStore.deleteItemAsync(KEY);
}
