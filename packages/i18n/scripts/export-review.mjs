// Writes docs/i18n-review.csv: one row per message (key, English, Thai) for a native Thai speaker to check.
// Run from the project root: npm run i18n:export   (no dependencies; it reads the catalog files as text.)
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../../..');
const dir = resolve(root, 'packages/i18n/src/messages');

const ENTRY = /^ {2}'([^']+)': '((?:[^'\\]|\\.)*)',$/gm;
const unescape = (s) => s.replace(/\\(.)/g, '$1');
const read = (file) => {
  const out = new Map();
  for (const m of readFileSync(resolve(dir, file), 'utf8').matchAll(ENTRY)) out.set(m[1], unescape(m[2]));
  return out;
};
const csv = (v) => `"${v.replace(/"/g, '""')}"`;
const holes = (s) => (s.match(/\{\{\w+\}\}/g) ?? []).sort().join(',');

const en = read('en.ts');
const th = read('th.ts');
const missing = [...en.keys()].filter((k) => !th.has(k));
const extra = [...th.keys()].filter((k) => !en.has(k));
if (missing.length > 0 || extra.length > 0) {
  console.error(`The catalogs do not match. Missing in Thai: ${missing.join(', ') || 'none'}. Only in Thai: ${extra.join(', ') || 'none'}.`);
  process.exit(1);
}

const rows = [['key', 'English', 'Thai (please review)', 'placeholders match', 'reviewer notes'].map(csv).join(',')];
for (const [key, english] of en) {
  const thai = th.get(key) ?? '';
  rows.push([key, english, thai, holes(english) === holes(thai) ? 'yes' : 'NO', ''].map(csv).join(','));
}
const target = resolve(root, 'docs/i18n-review.csv');
mkdirSync(dirname(target), { recursive: true });
// The byte order mark makes Excel and Numbers read the Thai text as UTF-8.
writeFileSync(target, `﻿${rows.join('\n')}\n`, 'utf8');
console.log(`Wrote ${rows.length - 1} messages to docs/i18n-review.csv`);
