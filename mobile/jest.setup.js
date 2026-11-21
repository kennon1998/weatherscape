jest.mock('@react-native-async-storage/async-storage', () =>
  require('@react-native-async-storage/async-storage/jest/async-storage-mock'),
);
jest.mock(
  'react-native-safe-area-context',
  () => require('react-native-safe-area-context/jest/mock').default,
);
// Reanimated runs on the UI thread, which Jest doesn't have. This stand-in still runs every
// animated style function once, so effect code is exercised; animations jump to their end value.
jest.mock('react-native-reanimated', () => {
  const { View } = require('react-native');
  const end = (v) => v;
  return {
    __esModule: true,
    default: { View },
    useSharedValue: (value) => ({ value }),
    useAnimatedStyle: (style) => style(),
    useReducedMotion: () => false,
    withTiming: end,
    withRepeat: end,
    withDelay: (_ms, v) => v,
    withSequence: (...steps) => steps[steps.length - 1],
    cancelAnimation: () => {},
    Easing: { linear: end },
  };
});
