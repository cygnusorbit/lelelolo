import { Audio } from 'expo-av';
import { useCallback, useEffect, useState } from 'react';
import { Vibration } from 'react-native';
import ringSound from '../../assets/ring.wav';

/** Wait, buzz, wait: repeated for as long as the ring is on. */
const VIBRATION_MS = [0, 400, 1100];

/**
 * Rings (sound and vibration, over and over) for as long as `on` is true, also when the tablet is on silent.
 * `failed` is true when the sound could not start (a browser blocks sound until the first tap): the screen says so and calls `retry` on a tap.
 */
export const useRing = (on: boolean): { failed: boolean; retry: () => void } => {
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (!on) { setFailed(false); return undefined; }
    let stopped = false;
    let sound: Audio.Sound | null = null;
    const start = async () => {
      try {
        await Audio.setAudioModeAsync({ playsInSilentModeIOS: true });
        const made = await Audio.Sound.createAsync(ringSound, { isLooping: true });
        if (stopped) { await made.sound.unloadAsync(); return; }
        sound = made.sound;
        await sound.playAsync();
        if (!stopped) setFailed(false);
      } catch (error) {
        console.warn('[ring] the sound could not start', error);
        if (!stopped) setFailed(true);
      }
    };
    void start();
    Vibration.vibrate(VIBRATION_MS, true);
    return () => {
      stopped = true;
      Vibration.cancel();
      if (sound) void sound.unloadAsync();
    };
  }, [on, attempt]);
  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return { failed, retry };
};
