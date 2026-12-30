-- 0109: the English message texts say "Vendor", the name in the Names table (MASTER_PLAN), not "provider".
-- Only the word is replaced, in the messages that carry it, so any other change the Master made to those texts stays.
-- Thai texts are not touched. Error messages are not message texts and are left as they are.
update message_templates set
  title_en = replace(replace(title_en, 'providers', 'Vendors'), 'provider', 'Vendor'),
  body_en = replace(replace(body_en, 'providers', 'Vendors'), 'provider', 'Vendor'),
  updated_at = now()
where key in ('order.accepted', 'order.on_the_way', 'order.arrived', 'request.new_offer', 'dispatch.provider_late',
              'alert.place_new_provider', 'franchise.unpaid_approvals_paused', 'invite.reminder', 'invite.tip')
  and (title_en ~ 'provider' or body_en ~ 'provider');
