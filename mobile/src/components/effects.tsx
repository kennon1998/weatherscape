// Weather effects for the room image area, drawn in code. Each effect is a few Animated.Views
// driven by one looping shared value. With "reduce motion" on, every effect holds a still frame.
import { useEffect, type ReactNode } from 'react';
import { StyleSheet, useWindowDimensions, View } from 'react-native';
import Animated, {
  cancelAnimation,
  Easing,
  useAnimatedStyle,
  useReducedMotion,
  useSharedValue,
  withDelay,
  withRepeat,
  withSequence,
  withTiming,
  type SharedValue,
} from 'react-native-reanimated';

import { effectColors } from '../theme';

export const HEIGHT = 140;
const range = (n: number) => Array.from({ length: n }, (_, i) => i);
const spread = (i: number) => (i * 0.618) % 1; // golden-ratio spacing looks random but is stable

/** 0 → 1 forever (or back and forth). Stays at `still` when the OS asks for reduced motion. */
function useLoop(duration: number, reverse = false, still = 0.5) {
  const t = useSharedValue(still);
  const reduce = useReducedMotion();
  useEffect(() => {
    if (reduce) return;
    t.value = 0;
    t.value = withRepeat(withTiming(1, { duration, easing: Easing.linear }), -1, reverse);
    return () => cancelAnimation(t);
  }, [duration, reverse, reduce, t]);
  return t;
}

// ---------- rain, snow, thunderstorm ----------

function Particle({ t, i, snow }: { t: SharedValue<number>; i: number; snow: boolean }) {
  const style = useAnimatedStyle(() => {
    const p = (t.value + spread(i)) % 1;
    const sway = snow ? Math.sin((p + spread(i)) * 2 * Math.PI) * 10 : 0;
    return { transform: [{ translateY: -20 + p * (HEIGHT + 40) }, { translateX: sway }] };
  });
  return <Animated.View style={[snow ? s.flake : s.drop, { left: `${(i * 37) % 100}%` }, style]} />;
}

export function Rain({ snow = false, count = 28 }: { snow?: boolean; count?: number }) {
  const t = useLoop(snow ? 7000 : 900);
  return range(count).map((i) => <Particle key={i} t={t} i={i} snow={snow} />);
}

export function Lightning() {
  const flash = useSharedValue(0);
  const reduce = useReducedMotion();
  useEffect(() => {
    if (reduce) return; // flashes are motion too; skip them entirely
    const strike = withSequence(
      withDelay(2600, withTiming(0.7, { duration: 60 })),
      withTiming(0, { duration: 120 }),
      withTiming(0.5, { duration: 60 }),
      withTiming(0, { duration: 400 }),
    );
    flash.value = withRepeat(strike, -1);
    return () => cancelAnimation(flash);
  }, [reduce, flash]);
  const style = useAnimatedStyle(() => ({ opacity: flash.value }));
  return <Animated.View style={[StyleSheet.absoluteFill, s.flash, style]} />;
}

// ---------- fog, cloudy ----------

function Band({ t, i, cloud }: { t: SharedValue<number>; i: number; cloud: boolean }) {
  const { width } = useWindowDimensions();
  const style = useAnimatedStyle(() => {
    const p = (t.value + spread(i)) % 1;
    const x = cloud ? p * (width + 220) - 220 : (p - 0.5) * width * 0.5;
    return { transform: [{ translateX: x }] };
  });
  const top = cloud ? 12 + i * 30 : 20 + i * 34;
  return <Animated.View style={[cloud ? s.cloud : s.fog, { top }, style]} />;
}

export function Drift({ cloud }: { cloud: boolean }) {
  const t = useLoop(cloud ? 26000 : 9000, !cloud);
  return range(3).map((i) => <Band key={i} t={t} i={i} cloud={cloud} />);
}

// ---------- clear, heat ----------

export function Sun() {
  const t = useLoop(4000, true);
  const style = useAnimatedStyle(() => ({ transform: [{ scale: 1 + t.value * 0.08 }] }));
  return (
    <Animated.View style={[s.sunGlow, style]}>
      <View style={s.sun} />
    </Animated.View>
  );
}

function Wave({ t, i }: { t: SharedValue<number>; i: number }) {
  const style = useAnimatedStyle(() => ({
    opacity: 0.15 + 0.2 * Math.abs(Math.sin((t.value + i * 0.25) * Math.PI)),
    transform: [{ translateX: Math.sin((t.value + i * 0.3) * 2 * Math.PI) * 12 }],
  }));
  return <Animated.View style={[s.heat, { top: 30 + i * 24 }, style]} />;
}

export function Heat() {
  const t = useLoop(2400);
  return range(4).map((i) => <Wave key={i} t={t} i={i} />);
}

// ---------- wind ----------

function Blade({ t, i }: { t: SharedValue<number>; i: number }) {
  const style = useAnimatedStyle(() => ({
    transform: [{ rotate: `${10 + Math.sin((t.value + spread(i) * 0.3) * 2 * Math.PI) * 14}deg` }],
  }));
  return (
    <Animated.View
      style={[s.blade, { left: `${2 + i * 6.5}%`, height: 30 + (i % 3) * 12 }, style]}
    />
  );
}

export function Grass() {
  const t = useLoop(1600);
  return range(15).map((i) => <Blade key={i} t={t} i={i} />);
}

// ---------- tremor ----------

/** Shakes its children once when mounted (tremor runs). Give it a key per room to replay. */
export function Shake({ active, children }: { active: boolean; children: ReactNode }) {
  const x = useSharedValue(0);
  const reduce = useReducedMotion();
  useEffect(() => {
    if (!active || reduce) return;
    const step = (to: number) => withTiming(to, { duration: 50 });
    x.value = withSequence(step(-8), step(8), step(-6), step(6), step(-3), step(0));
  }, [active, reduce, x]);
  const style = useAnimatedStyle(() => ({ transform: [{ translateX: x.value }] }));
  return <Animated.View style={style}>{children}</Animated.View>;
}

const s = StyleSheet.create({
  drop: {
    position: 'absolute',
    top: 0,
    width: 2,
    height: 14,
    borderRadius: 1,
    backgroundColor: effectColors.rain,
  },
  flake: {
    position: 'absolute',
    top: 0,
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: effectColors.snow,
  },
  flash: { backgroundColor: effectColors.flash },
  fog: {
    position: 'absolute',
    left: '-25%',
    width: '150%',
    height: 36,
    borderRadius: 18,
    backgroundColor: effectColors.fog,
  },
  cloud: {
    position: 'absolute',
    left: 0,
    width: 180,
    height: 44,
    borderRadius: 22,
    backgroundColor: effectColors.cloud,
  },
  sunGlow: {
    position: 'absolute',
    top: 18,
    right: 28,
    width: 104,
    height: 104,
    borderRadius: 52,
    backgroundColor: effectColors.sunGlow,
    alignItems: 'center',
    justifyContent: 'center',
  },
  sun: { width: 64, height: 64, borderRadius: 32, backgroundColor: effectColors.sun },
  heat: {
    position: 'absolute',
    left: '-10%',
    width: '120%',
    height: 10,
    borderRadius: 5,
    backgroundColor: effectColors.heat,
  },
  blade: {
    position: 'absolute',
    bottom: -4,
    width: 5,
    borderRadius: 3,
    backgroundColor: effectColors.grass,
    transformOrigin: 'bottom',
  },
});
