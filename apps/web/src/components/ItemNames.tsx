'use client';
import { useState, type ReactNode } from 'react';
import { Button, Card, Muted, Notice, Row, Select } from './ui';
import { TranslationEditor, saveExtraTexts } from './TranslationEditor';
import { getClient } from '../lib/supabase';
import { tooLongProblem, type Texts } from '../lib/translationTexts';
import { useAction } from '../lib/useLoad';

/** An item whose only translated text is its name: English is the item's own column (the only required text), every other language, Thai included, is a translation. */
export type NamedItem = { id: string; label: string; english: string };
type Props = {
  entity: 'badge' | 'country'; maxLength: number;
  title: string; intro: ReactNode; pickLabel: string; pickPlaceholder: string; saveLabel: string; hint: string;
  items: readonly NamedItem[]; onSaved: () => Promise<void>;
};

const NameForm = ({ item, props }: { item: NamedItem; props: Props }) => {
  const client = getClient();
  const { busy, message, run } = useAction();
  const [problem, setProblem] = useState<string | null>(null);
  const [texts, setTexts] = useState<Texts>({});
  const save = async () => {
    if (!client) return;
    const tooLong = tooLongProblem(texts, () => props.maxLength);
    if (tooLong) { setProblem(tooLong); return; }
    setProblem(null);
    await run(async () => {
      const extra = await saveExtraTexts(props.entity, item.id, texts);
      return { error: extra ? { message: extra } : null };
    }, `${item.english} saved`, props.onSaved);
  };
  return (
    <>
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      {problem ? <Notice kind="error">{problem}</Notice> : null}
      <TranslationEditor franchiseId={null} entity={props.entity} itemId={item.id} english={{ title: item.english, body: '' }} texts={texts} onTexts={setTexts} disabled={busy}
        fields={['title']} labels={{ title: 'Name', body: 'Text' }} hint={props.hint} />
      <Row><Button label={props.saveLabel} onClick={() => { void save(); }} disabled={busy} /></Row>
    </>
  );
};

export const ItemNames = (props: Props) => {
  const [pick, setPick] = useState('');
  const chosen = props.items.find((i) => i.id === pick);
  return (
    <Card title={props.title}>
      <Muted>{props.intro}</Muted>
      <Select label={props.pickLabel} value={pick} onChange={setPick} options={[{ value: '', label: props.pickPlaceholder }, ...props.items.map((i) => ({ value: i.id, label: i.label }))]} />
      {chosen ? <NameForm key={chosen.id} item={chosen} props={props} /> : null}
    </Card>
  );
};
