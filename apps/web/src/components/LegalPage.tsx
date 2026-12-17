import { colors, sizes, spacing, textStyles } from '@lelelolo/tokens';

export type LegalSection = { heading: string; body: readonly string[] };
export type LegalText = { title: string; draftNote: string; sections: readonly LegalSection[] };

const Document = ({ text, lang }: { text: LegalText; lang: 'en' | 'th' }) => (
  <article lang={lang} style={{ display: 'flex', flexDirection: 'column', gap: spacing.md }}>
    <h2 style={{ ...textStyles.h1, margin: 0 }}>{text.title}</h2>
    <p role="note" style={{ ...textStyles.body, margin: 0, padding: spacing.md, background: colors.primarySoft }}>{text.draftNote}</p>
    {text.sections.map((s) => (
      <section key={s.heading} style={{ display: 'flex', flexDirection: 'column', gap: spacing.sm }}>
        <h3 style={{ ...textStyles.h2, margin: 0 }}>{s.heading}</h3>
        {s.body.map((p) => <p key={p} style={{ ...textStyles.body, margin: 0, lineHeight: 1.5 }}>{p}</p>)}
      </section>
    ))}
  </article>
);

/** A legal page in English and Thai, one after the other so nobody has to find a language switch. The text is a draft until a lawyer has reviewed it. */
export const LegalPage = ({ en, th }: { en: LegalText; th: LegalText }) => (
  <main style={{ maxWidth: sizes.pageWide, margin: '0 auto', padding: spacing.lg, display: 'flex', flexDirection: 'column', gap: spacing.xl }}>
    <nav aria-label="Language" style={{ ...textStyles.body, display: 'flex', gap: spacing.lg }}>
      <a href="#en" style={{ color: colors.primaryInk }}>English</a>
      <a href="#th" style={{ color: colors.primaryInk }}>ภาษาไทย</a>
    </nav>
    <div id="en"><Document text={en} lang="en" /></div>
    <div id="th"><Document text={th} lang="th" /></div>
  </main>
);
