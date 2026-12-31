import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';

/**
 * Guards the rule "no sentence a person reads is typed into a screen". It scans the app and shared code for English words in
 * JSX text, in label/title/placeholder props and in error messages, and fails with the file and line so the text can move to the catalog.
 * The admin website is English only on purpose (see docs/STATUS.md), so apps/web is not scanned.
 */
const root = process.env.LELELOLO_ROOT ?? fileURLToPath(new URL('../../..', import.meta.url));
const SCANNED = [
  'apps/customer/app', 'apps/customer/src', 'apps/vendor/app', 'apps/vendor/src', 'apps/store/app', 'apps/store/src', 'apps/driver/app', 'apps/driver/src',
  'packages/ui/src', 'packages/supabase/src', 'packages/types/src', 'packages/vendor-core/src', 'packages/discovery/src',
];

const PATTERNS: ReadonlyArray<{ name: string; re: RegExp }> = [
  { name: 'text between JSX tags', re: />[A-Za-z][^<>{}=]*[a-z]{3}[^<>{}=]*<\// },
  { name: 'string in a label/title/placeholder prop', re: /\b(label|title|placeholder|accessibilityLabel|headerTitle)="[A-Za-z]/ },
  { name: 'English message text', re: /\b(message|setError|setProblem|setLoadError|setPhotoError|setLocationMessage|Alert\.alert)\(?:? ?['"`][A-Z][a-z]+ [a-z]/ },
];

const files = (dir: string): string[] => readdirSync(dir).flatMap((name) => {
  const full = join(dir, name);
  if (statSync(full).isDirectory()) return name === 'node_modules' ? [] : files(full);
  return /\.(ts|tsx)$/.test(name) && !/\.test\.(ts|tsx)$/.test(name) ? [full] : [];
});

describe('no hard-coded English text in the apps', () => {
  it('finds none in JSX, props or messages', () => {
    const hits: string[] = [];
    for (const area of SCANNED) {
      for (const file of files(join(root, area))) {
        readFileSync(file, 'utf8').split('\n').forEach((line, i) => {
          if (/^\s*(\/\/|\*|\/\*)/.test(line)) return;
          for (const p of PATTERNS) if (p.re.test(line)) hits.push(`${relative(root, file)}:${i + 1} (${p.name}) ${line.trim().slice(0, 100)}`);
        });
      }
    }
    expect(hits, `Move these to packages/i18n/src/messages:\n${hits.join('\n')}`).toEqual([]);
  });
});
