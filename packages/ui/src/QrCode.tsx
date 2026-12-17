import { useMemo } from 'react';
import { View } from 'react-native';
import { create } from 'qrcode';
import { colors } from '@lelelolo/tokens';

const QUIET_MODULES = 4; // the blank border the QR standard asks for
type Run = { dark: boolean; length: number };

/** One row of the code as stretches of the same colour, so a 29 x 29 code is a few hundred small views, not thousands. */
const rowRuns = (isDark: (row: number, col: number) => boolean, total: number, row: number): Run[] => {
  const runs: Run[] = [];
  for (let col = 0; col < total; col += 1) {
    const dark = isDark(row, col);
    const last = runs[runs.length - 1];
    if (last && last.dark === dark) last.length += 1; else runs.push({ dark, length: 1 });
  }
  return runs;
};

/** A QR code drawn with plain views (no image, no native module), so it works on iPhone, Android and the web alike. */
export const QrCode = ({ value, size = 220, label }: { value: string; size?: number; label: string }) => {
  const layout = useMemo(() => {
    const modules = create(value, { errorCorrectionLevel: 'M' }).modules;
    const total = modules.size + QUIET_MODULES * 2;
    const isDark = (row: number, col: number): boolean => {
      const r = row - QUIET_MODULES;
      const c = col - QUIET_MODULES;
      return r >= 0 && c >= 0 && r < modules.size && c < modules.size && modules.get(r, c) === 1;
    };
    return { total, rows: Array.from({ length: total }, (_, row) => rowRuns(isDark, total, row)) };
  }, [value]);
  const cell = Math.max(1, Math.floor(size / layout.total));
  return (
    <View accessible accessibilityRole="image" accessibilityLabel={label} style={{ width: cell * layout.total, backgroundColor: colors.qrPaper, alignSelf: 'center' }}>
      {layout.rows.map((runs, row) => (
        <View key={row} style={{ flexDirection: 'row', height: cell }}>
          {runs.map((run, i) => <View key={i} style={{ width: run.length * cell, height: cell, backgroundColor: run.dark ? colors.qrInk : colors.qrPaper }} />)}
        </View>
      ))}
    </View>
  );
};
