import { useState } from 'react';
import { StyleSheet, Text, TextInput, View } from 'react-native';

import { HELP_TEXT, parseCommand, UNKNOWN_TEXT } from '../lib/commands';
import { colors, font, radius, space, TAP } from '../theme';

type Props = { choiceCount: number; onChoose: (index: number) => void; disabled?: boolean };

export function CommandInput({ choiceCount, onChoose, disabled }: Props) {
  const [text, setText] = useState('');
  const [hint, setHint] = useState<string | null>(null);

  const submit = () => {
    const command = parseCommand(text, choiceCount);
    setText('');
    if (command.kind === 'choose') {
      setHint(null);
      onChoose(command.index);
    } else {
      setHint(command.kind === 'help' ? HELP_TEXT : UNKNOWN_TEXT);
    }
  };

  return (
    <View>
      {hint && (
        <Text style={styles.hint} accessibilityLiveRegion="polite">
          {hint}
        </Text>
      )}
      <TextInput
        value={text}
        onChangeText={setText}
        onSubmitEditing={submit}
        editable={!disabled}
        placeholder="Type /left, /straight, /right or /help"
        placeholderTextColor={colors.muted}
        accessibilityLabel="Command"
        accessibilityHint="Type a command and press enter"
        autoCapitalize="none"
        autoCorrect={false}
        returnKeyType="go"
        style={styles.input}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  input: {
    minHeight: TAP,
    borderRadius: radius.sm,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.panel,
    color: colors.text,
    fontSize: font.body,
    fontFamily: 'monospace',
    paddingHorizontal: space.md,
  },
  hint: { color: colors.muted, fontSize: font.small, marginBottom: space.sm, fontStyle: 'italic' },
});
