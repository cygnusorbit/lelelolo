import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("radius-step-slider")

# 1. Tokens for the slider (rule 16: no sizes outside tokens).
p.replace_once(
    "packages/tokens/src/index.ts",
    "toggleKnob: 22, labelColumn: 64,",
    "toggleKnob: 22, sliderThumb: 24, sliderTrack: 4, labelColumn: 64,",
)

# 2. New shared component.
p.create("packages/ui/src/StepSlider.tsx", r"""import { useMemo, useRef, useState } from 'react';
import { PanResponder, Text, View } from 'react-native';
import type { AccessibilityActionEvent } from 'react-native';
import { colors, fontSizes, fontWeights, minHitArea, radius, sizes } from '@lelelolo/tokens';

export type StepSliderProps = {
  steps: readonly number[];
  value: number;
  onValueChange: (next: number) => void;
  formatValue: (step: number) => string;
  label: string;
  disabled?: boolean;
};

const THUMB = sizes.sliderThumb;
const LABEL_W = sizes.labelColumn;

/** Index of the step nearest to value (value may be outside the list after a data change). */
export const nearestStepIndex = (steps: readonly number[], value: number): number =>
  steps.reduce((best, s, i) => (Math.abs(s - value) < Math.abs((steps[best] ?? s) - value) ? i : best), 0);

/** Step index under a touch at offsetX inside a slider of the given width. Thumb centres line up with the labels below. */
export const stepIndexAt = (offsetX: number, width: number, count: number): number => {
  const usable = width - LABEL_W;
  if (count < 2 || usable <= 0) return 0;
  const i = Math.round(((offsetX - LABEL_W / 2) / usable) * (count - 1));
  return Math.min(count - 1, Math.max(0, i));
};

/**
 * Slider that snaps to fixed steps (for example the search radius). Drag the thumb or tap a label;
 * screen readers swipe up and down. Built on PanResponder, so no extra library and it runs on iOS, Android and web.
 */
export const StepSlider = ({ steps, value, onValueChange, formatValue, label, disabled = false }: StepSliderProps) => {
  const ref = useRef<View>(null);
  const [width, setWidth] = useState(0);
  const pageX = useRef(0);
  const latest = useRef({ steps, value, onValueChange, disabled, width });
  latest.current = { steps, value, onValueChange, disabled, width };

  const responder = useMemo(() => {
    const selectAt = (x: number) => {
      const l = latest.current;
      const next = l.steps[stepIndexAt(x - pageX.current, l.width, l.steps.length)];
      if (next === undefined || next === l.value) return;
      l.value = next; // avoid repeat calls before the parent re-renders
      l.onValueChange(next);
    };
    return PanResponder.create({
      onStartShouldSetPanResponder: () => !latest.current.disabled,
      onMoveShouldSetPanResponder: () => !latest.current.disabled,
      onPanResponderTerminationRequest: () => false, // keep the drag when inside a ScrollView
      onPanResponderGrant: (e) => {
        const x = e.nativeEvent.pageX;
        ref.current?.measure((_x, _y, w, _h, px) => {
          pageX.current = px; // re-measured each touch: the filter panel scrolls
          latest.current.width = w;
          selectAt(x);
        });
      },
      onPanResponderMove: (_e, g) => selectAt(g.moveX),
    });
  }, []);

  const index = nearestStepIndex(steps, value);
  const current = steps[index];
  const gap = steps.length > 1 ? (width - LABEL_W) / (steps.length - 1) : 0;
  const fill = width > 0 ? index * gap : 0;

  const onAction = (e: AccessibilityActionEvent) => {
    const delta = e.nativeEvent.actionName === 'increment' ? 1 : e.nativeEvent.actionName === 'decrement' ? -1 : 0;
    const next = steps[Math.min(steps.length - 1, Math.max(0, index + delta))];
    if (!disabled && next !== undefined && next !== value) onValueChange(next);
  };

  return (
    <View
      ref={ref}
      onLayout={(e) => setWidth(e.nativeEvent.layout.width)}
      {...responder.panHandlers}
      accessible
      accessibilityRole="adjustable"
      accessibilityLabel={label}
      accessibilityValue={{ text: current === undefined ? '' : formatValue(current) }}
      accessibilityState={{ disabled }}
      accessibilityActions={[{ name: 'increment' }, { name: 'decrement' }]}
      onAccessibilityAction={onAction}
      style={{ opacity: disabled ? 0.5 : 1 }}
    >
      <View style={{ height: minHitArea, justifyContent: 'center' }}>
        <View style={{ height: sizes.sliderTrack, marginHorizontal: LABEL_W / 2, borderRadius: radius.pill, backgroundColor: colors.toggleOff }} />
        <View style={{ position: 'absolute', left: LABEL_W / 2, width: fill, height: sizes.sliderTrack, borderRadius: radius.pill, backgroundColor: colors.primary }} />
        {width > 0 ? (
          <View style={{ position: 'absolute', left: LABEL_W / 2 + fill - THUMB / 2, width: THUMB, height: THUMB, borderRadius: radius.pill, backgroundColor: colors.toggleKnob, borderWidth: sizes.borderThick, borderColor: colors.primary }} />
        ) : null}
      </View>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
        {steps.map((s, i) => (
          <Text
            key={s}
            style={{ width: LABEL_W, textAlign: 'center', fontSize: fontSizes.caption, color: i === index ? colors.primary : colors.textMuted, fontWeight: i === index ? fontWeights.bold : fontWeights.regular }}
          >
            {formatValue(s)}
          </Text>
        ))}
      </View>
    </View>
  );
};
""")

# 3. Export it.
p.replace_once("packages/ui/src/index.ts", "export * from './ToggleSwitch';\n", "export * from './ToggleSwitch';\nexport * from './StepSlider';\n")

# 4. Radius buttons -> slider.
F = "apps/customer/src/components/FilterPanel.tsx"
p.replace_once(F, "import { Button, ToggleSwitch } from '@lelelolo/ui';", "import { Button, StepSlider, ToggleSwitch } from '@lelelolo/ui';")
p.replace_once(F,
"""    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
      {RADIUS_STEPS_M.map((m) => (
        <Button key={m} label={`${m / 1000} km`} variant={m === p.radiusM ? 'primary' : 'secondary'} onPress={() => p.onRadius(m)} />
      ))}
    </View>
""",
"""    <StepSlider label="Search radius" steps={RADIUS_STEPS_M} value={p.radiusM} onValueChange={p.onRadius} formatValue={(m) => `${m / 1000} km`} />
""")

p.apply()
