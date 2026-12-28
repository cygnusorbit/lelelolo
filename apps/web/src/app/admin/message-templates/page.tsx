'use client';
import { MessageTemplatesManager } from '../../../components/MessageTemplatesManager';
import { Shell } from '../../../components/Shell';

/** Master: the text of every message the apps and the server send, in English and in each language. Which languages exist is set on Languages. */
export default function AdminMessageTemplates() {
  return (
    <Shell area="master" title="Message templates">
      <MessageTemplatesManager />
    </Shell>
  );
}
