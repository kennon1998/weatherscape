import { Text, View } from 'react-native';

import { colors, font } from '../src/theme';

export default function SettingsScreen() {
  return (
    <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
      <Text style={{ color: colors.text, fontSize: font.h2 }}>Settings</Text>
    </View>
  );
}
