import { colors, fontSizes, spacing } from '@lelelolo/tokens';

export type LegalSection = { heading: string; body: readonly string[] };
export type LegalText = { title: string; draftNote: string; sections: readonly LegalSection[] };

const Document = ({ text, lang }: { text: LegalText; lang: 'en' | 'th' }) => (
  <article lang={lang} style={{ display: 'flex', flexDirection: 'column', gap: spacing.md }}>
    <h2 style={{ fontSize: fontSizes.headline, margin: 0, color: colors.text }}>{text.title}</h2>
    <p role="note" style={{ margin: 0, padding: spacing.md, background: colors.primarySoft, color: colors.text, fontSize: fontSizes.body }}>{text.draftNote}</p>
    {text.sections.map((s) => (
      <section key={s.heading} style={{ display: 'flex', flexDirection: 'column', gap: spacing.sm }}>
        <h3 style={{ fontSize: fontSizes.title, margin: 0, color: colors.text }}>{s.heading}</h3>
        {s.body.map((p) => <p key={p} style={{ margin: 0, fontSize: fontSizes.body, lineHeight: 1.5, color: colors.text }}>{p}</p>)}
      </section>
    ))}
  </article>
);

/** A legal page in English and Thai, one after the other so nobody has to find a language switch. The text is a draft until a lawyer has reviewed it. */
export const LegalPage = ({ en, th }: { en: LegalText; th: LegalText }) => (
  <main style={{ maxWidth: 760, margin: '0 auto', padding: spacing.lg, display: 'flex', flexDirection: 'column', gap: spacing.xl }}>
    <nav aria-label="Language" style={{ display: 'flex', gap: spacing.lg, fontSize: fontSizes.body }}>
      <a href="#en" style={{ color: colors.primaryInk }}>English</a>
      <a href="#th" style={{ color: colors.primaryInk }}>ภาษาไทย</a>
    </nav>
    <div id="en"><Document text={en} lang="en" /></div>
    <div id="th"><Document text={th} lang="th" /></div>
  </main>
);
