'use client';
import { useEffect, useState } from 'react';
import { ProSettingsRowSchema, parsePalette } from '@lelelolo/types';
import { Shell } from '../../../components/Shell';
import { BillingSettingsCard } from '../../../components/BillingSettingsCard';
import { PaymentMethodsCard } from '../../../components/PaymentMethodsCard';
import { ProRoster } from '../../../components/ProRoster';
import { Area, Button, Card, Field, Muted, Notice, Row, Switch } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

/** The Master's Pro switch: is everyone Pro (the beta), how strong the search boost is, and which shop colours Pro vendors may pick. */
export default function Plans() {
  const client = getClient();
  const settings = useLoad(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const { data, error } = await client.from('pro_settings').select('everyone_pro, boost_percent, palette').maybeSingle();
    if (error) return { data: null, error };
    const parsed = ProSettingsRowSchema.safeParse(data);
    return parsed.success ? { data: parsed.data, error: null } : { data: null, error: { message: 'The settings could not be read.' } };
  });
  const { busy, message, run } = useAction();
  const [everyone, setEveryone] = useState(true);
  const [boost, setBoost] = useState('0');
  const [palette, setPalette] = useState('');
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    if (settings.data) { setEveryone(settings.data.everyone_pro); setBoost(String(settings.data.boost_percent)); setPalette(settings.data.palette.join('\n')); }
  }, [settings.data]);

  const save = async () => {
    if (!client) return;
    const colours = parsePalette(palette);
    const percent = Number(boost);
    if (!colours.ok) { setProblem('Write 1 to 12 colours like #1494b8, separated by spaces or new lines.'); return; }
    if (!Number.isInteger(percent) || percent < 0 || percent > 50) { setProblem('The boost is a whole number from 0 to 50.'); return; }
    setProblem(null);
    await run(async () => client.rpc('set_pro_settings', { p_everyone: everyone, p_boost: percent, p_palette: colours.colours }), 'Saved', settings.reload);
  };

  return (
    <Shell area="master" title="Pro and plans">
      <Card title="Pro settings">
        <Muted>While "Everyone has Pro" is on (the beta), every vendor can use the Pro tools: the customer list and reminders, the daily earnings chart, shop visits, best sellers and shop colours. Turn it off when paid plans start; after that only vendors with a Pro date keep them.</Muted>
        {settings.error ? <Notice kind="error">{settings.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Switch label={everyone ? 'Everyone has Pro' : 'Only vendors with a Pro date'} value={everyone} disabled={busy} onChange={setEveryone} />
        <Row><Field kind="integer" label="Search boost for Pro vendors (0 to 50 percent)" inputMode="numeric" value={boost} onChange={setBoost} maxLength={2} /></Row>
        <Muted>The boost makes a Pro vendor count as that much closer when customers sort by nearest, and wins ties when they sort by top rated. It never lets a vendor outside the chosen radius appear. It has no effect while everyone has Pro, and 0 turns it off.</Muted>
        <Area label="Shop colours Pro vendors may pick (up to 12)" value={palette} onChange={setPalette} rows={4} />
        {problem ? <Notice kind="error">{problem}</Notice> : null}
        <Row><Button label="Save Pro settings" onClick={() => { void save(); }} disabled={busy} /></Row>
      </Card>
      <PaymentMethodsCard />
      <BillingSettingsCard />
      <ProRoster />
    </Shell>
  );
}
