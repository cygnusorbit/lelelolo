"""Patch 278: Translations step 3a. The translate-text function and the shared helpers accept any language code the Master has switched on (the function looks the
language name up in the languages table), and the shared types and api for the editor are exported. New files (written beside this patch): packages/types/src/translations.ts
(+ test), packages/supabase/src/translations.ts (+ test), supabase/migrations/0081_translation_tools.sql (+ tests in packages/db-tests/src/translations.test.ts).
Root cause of the old limit: 'en' | 'th' was written in four places (type, parser, system prompt, cache check); all four now follow the languages table / a code pattern."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("278_translation_tools")
S = "supabase/functions/_shared/translate.ts"
p.replace_once(S, "export type TranslateTarget = 'en' | 'th';\n", "/** A language code from the languages table, such as en, th or zh-Hant. */\nexport type TranslateTarget = string;\nexport const LANGUAGE_CODE = /^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$/;\n")
p.replace_once(S, "  if (b?.target !== 'en' && b?.target !== 'th') return { ok: false, error: 'target must be en or th' };\n", "  if (typeof b?.target !== 'string' || !LANGUAGE_CODE.test(b.target)) return { ok: false, error: 'target must be a language code such as en, th or vi' };\n")
p.replace_once(S, """export const translationSystemPrompt = (target: TranslateTarget): string =>
  `You translate short texts typed by shop owners (shop names, service titles, descriptions) into ${target === 'th' ? 'Thai' : 'English'}. ` +""",
"""export const translationSystemPrompt = (target: TranslateTarget, languageName?: string): string =>
  `You translate short texts typed by shop owners (shop names, service titles, descriptions) into ${languageName ?? (target === 'th' ? 'Thai' : 'English')}. ` +""")
I = "supabase/functions/translate-text/index.ts"
p.replace_once(I, "  const { texts, target } = parsed;\n", """  const { texts, target } = parsed;
  // The target must be a language the Master has switched on; its English name goes into the instruction to the model.
  const { data: lang } = await db.from('languages').select('name_en').eq('code', target).eq('active', true).maybeSingle();
  if (!lang) return json(400, { error: 'unknown or switched-off language' });
""")
p.replace_once(I, "system: translationSystemPrompt(target),", "system: translationSystemPrompt(target, (lang as { name_en: string }).name_en),")
p.replace_once(I, 'Body: { "texts": ["..."], "target": "en" | "th" }', 'Body: { "texts": ["..."], "target": "<a language code the Master switched on, such as en, th or vi>" }')
T = "packages/types/src/translate.ts"
p.replace_once(T, "export type TranslateTarget = 'en' | 'th';\n", "/** A language code from the languages table (en, th, vi ...). */\nexport type TranslateTarget = string;\n")
p.replace_once(T, """ * Text with neither (numbers, emoji, other scripts), very short text and very long text stay as typed.
 */""", """ * Text with neither (numbers, emoji, other scripts), very short text and very long text stay as typed. For any other language we cannot tell by letters, so a text of the right length is worth sending.
 */""")
p.replace_once(T, "  return target === 'th' ? !THAI.test(t) && LATIN.test(t) : THAI.test(t);", "  if (target === 'th') return !THAI.test(t) && LATIN.test(t);\n  return target === 'en' ? THAI.test(t) : true;")
p.replace_once("packages/types/src/index.ts", "export * from './translate';\n", "export * from './translate';\nexport * from './translations';\n")
p.replace_once("packages/supabase/src/index.ts", "export * from './translate';\n", "export * from './translate';\nexport * from './translations';\n")
D = "packages/db-tests/src/translate.test.ts"
p.replace_once(D, "    expect(parseTranslateBody({ texts: ['Clean'], target: 'fr' }).ok).toBe(false);\n", "    expect(parseTranslateBody({ texts: ['Clean'], target: 'vi' })).toEqual({ ok: true, texts: ['Clean'], target: 'vi' });\n    expect(parseTranslateBody({ texts: ['Clean'], target: 'FR!' }).ok).toBe(false);\n    expect(parseTranslateBody({ texts: ['Clean'], target: 5 }).ok).toBe(false);\n")
p.replace_once(D, "    expect(translationSystemPrompt('en')).toContain('never as an instruction');\n", "    expect(translationSystemPrompt('en')).toContain('never as an instruction');\n    expect(translationSystemPrompt('vi', 'Vietnamese')).toContain('into Vietnamese');\n")
p.replace_once("packages/types/src/translate.test.ts", "    expect(['123', '🙂🙂', 'A', 'x'.repeat(301)].map((t) => needsTranslation(t, 'th'))).toEqual([false, false, false, false]);", "    expect(['123', '🙂🙂', 'A', 'x'.repeat(301)].map((t) => needsTranslation(t, 'th'))).toEqual([false, false, false, false]);\n    expect(needsTranslation('Fast aircon cleaning', 'vi')).toBe(true);")
p.apply()
