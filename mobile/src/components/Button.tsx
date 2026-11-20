import { Pressable, StyleSheet, Text } from 'react-native';

import { colors, font, radius, space, TAP } from '../theme';

type Props = {
  label: string;
  onPress: () => void;
  variant?: 'primary' | 'secondary';
  disabled?: boolean;
  accessibilityLabel?: string;
  selected?: boolean;
};

/** The large rounded button used everywhere. */
export function Button({
  label,
  onPress,
  variant = 'secondary',
  disabled,
  accessibilityLabel,
  selected,
}: Props) {
  const primary = variant === 'primary' || selected;
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel ?? label}
      accessibilityState={{ disabled: !!disabled, selected: !!selected }}
      style={({ pressed }) => [
        styles.base,
        primary ? styles.primary : styles.secondary,
        (pressed || disabled) && styles.dim,
      ]}
    >
      <Text style={[styles.label, primary && styles.primaryLabel]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  base: {
    minHeight: TAP,
    borderRadius: radius.md,
    paddingHorizontal: space.lg,
    paddingVertical: space.md,
    justifyContent: 'center',
    borderWidth: 1,
  },
  primary: { backgroundColor: colors.accent, borderColor: colors.accent },
  secondary: { backgroundColor: colors.panel, borderColor: colors.border },
  dim: { opacity: 0.6 },
  label: { color: colors.text, fontSize: font.h3, fontWeight: '700', textAlign: 'center' },
  primaryLabel: { color: colors.onAccent },
});
