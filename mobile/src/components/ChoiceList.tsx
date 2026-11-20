import { StyleSheet, View } from 'react-native';

import type { Room } from '../api/client';
import { space } from '../theme';
import { Button } from './Button';

type Props = { choices: Room['choices']; onChoose: (choiceId: string) => void; disabled?: boolean };

export function ChoiceList({ choices, onChoose, disabled }: Props) {
  return (
    <View style={styles.list}>
      {choices.map((c, i) => (
        <Button
          key={c.id}
          label={`${i + 1}. ${c.text}`}
          accessibilityLabel={`Choice ${i + 1}: ${c.text}`}
          onPress={() => onChoose(c.id)}
          disabled={disabled}
        />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({ list: { gap: space.sm } });
