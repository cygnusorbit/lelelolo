'use client';
import { ItemNames } from './ItemNames';

export type BadgeRow = { id: string; code: string; name_en: string };

/** One badge's name in every language (the badge name is up to 40 letters). */
export const BadgeNames = ({ badges, onSaved }: { badges: readonly BadgeRow[]; onSaved: () => Promise<void> }) => (
  <ItemNames entity="badge" maxLength={40} title="Badge names" pickLabel="Badge" pickPlaceholder="Choose a badge" saveLabel="Save badge names"
    intro="The name of a badge in each language. English is the name in the Badges table above. A language with no name shows the English name."
    hint="Choose a language, then write the badge name in it. Every language is optional."
    items={badges.map((b) => ({ id: b.id, label: `${b.code} · ${b.name_en}`, english: b.name_en }))} onSaved={onSaved} />
);
