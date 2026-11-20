import { Modal, StyleSheet, Text, View } from 'react-native';

import type { ChooseResult } from '../api/client';
import { colors, font, radius, space } from '../theme';
import { Button } from './Button';

type Props = {
  result: ChooseResult | null;
  endingName?: string;
  onClose: () => void;
  onSeeEndings: () => void;
  onPlayAgain: () => void;
};

// Icon and a word with every color, so color is never the only signal.
const LOOK = {
  death: { icon: '☠️', title: 'You died', color: colors.danger, bg: colors.dangerBg },
  win: { icon: '🏆', title: 'You won!', color: colors.gold, bg: colors.goldBg },
  restart: { icon: '↩️', title: 'Back to the start', color: colors.text, bg: colors.panel },
};

/** Bottom sheet after a death, a win or a restart. Other outcomes are shown as a toast. */
export function OutcomeSheet({ result, endingName, onClose, onSeeEndings, onPlayAgain }: Props) {
  const outcome = result?.outcome;
  if (outcome !== 'death' && outcome !== 'win' && outcome !== 'restart') return null;
  const look = LOOK[outcome];

  return (
    <Modal transparent animationType="slide" visible onRequestClose={onClose}>
      <View style={styles.scrim}>
        <View
          style={[styles.sheet, { backgroundColor: look.bg, borderColor: look.color }]}
          accessibilityViewIsModal
        >
          <Text style={[styles.title, { color: look.color }]} accessibilityRole="header">
            {look.icon} {look.title}
          </Text>
          {result!.message && <Text style={styles.message}>{result!.message}</Text>}
          {outcome === 'win' && (
            <>
              <Text style={[styles.ending, { color: look.color }]}>{endingName}</Text>
              <Text style={styles.message}>
                {result!.run.moves} moves · {result!.run.deaths} deaths
              </Text>
              <Button label="See endings" variant="primary" onPress={onSeeEndings} />
              <Button label="Play again" onPress={onPlayAgain} />
            </>
          )}
          {outcome === 'death' && <Button label="Try again" variant="primary" onPress={onClose} />}
          {outcome === 'restart' && <Button label="Continue" variant="primary" onPress={onClose} />}
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  scrim: { flex: 1, justifyContent: 'flex-end', backgroundColor: colors.scrim },
  sheet: {
    gap: space.md,
    padding: space.lg,
    paddingBottom: space.xl,
    borderTopLeftRadius: radius.md,
    borderTopRightRadius: radius.md,
    borderWidth: 2,
  },
  title: { fontSize: font.h2, fontWeight: '800' },
  ending: { fontSize: font.h2, fontWeight: '700' },
  message: { color: colors.text, fontSize: font.body, lineHeight: 24 },
});
