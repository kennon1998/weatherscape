import { useEffect, useState } from 'react';
import { AccessibilityInfo, Pressable, StyleSheet, Text } from 'react-native';

import type { Room } from '../api/client';
import { colors, font, radius, space } from '../theme';

const CHARS_PER_TICK = 2;
const TICK_MS = 16;

/** Region and room name, then the description typed out. Tap to skip. Give it a key per room. */
export function RoomCard({ room }: { room: Room }) {
  const full = room.description;
  const [shown, setShown] = useState(0);

  useEffect(() => {
    let timer: ReturnType<typeof setInterval> | undefined;
    let cancelled = false;
    AccessibilityInfo.isReduceMotionEnabled().then((reduce) => {
      if (cancelled) return;
      if (reduce) return setShown(full.length);
      timer = setInterval(() => {
        setShown((n) => {
          if (n + CHARS_PER_TICK >= full.length) clearInterval(timer);
          return Math.min(n + CHARS_PER_TICK, full.length);
        });
      }, TICK_MS);
    });
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [full]);

  return (
    <>
      <Text style={styles.region}>{room.region_name}</Text>
      <Text style={styles.name} accessibilityRole="header">
        {room.name}
      </Text>
      <Pressable
        onPress={() => setShown(full.length)}
        accessibilityLabel={full}
        accessibilityHint="Tap to show all the text"
        style={styles.card}
      >
        <Text style={styles.text}>{full.slice(0, shown)}</Text>
      </Pressable>
    </>
  );
}

const styles = StyleSheet.create({
  region: {
    color: colors.accent,
    fontSize: font.small,
    fontWeight: '700',
    textTransform: 'uppercase',
  },
  name: { color: colors.text, fontSize: font.h2, fontWeight: '800', marginBottom: space.sm },
  card: {
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.sm,
    backgroundColor: colors.panel,
    padding: space.md,
    minHeight: 120,
  },
  text: { color: colors.text, fontSize: font.body, lineHeight: 24 },
});
