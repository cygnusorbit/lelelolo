"""Patch 245: the last baht labels, the Bangkok end-of-day and the 100 divisions go; amounts follow the Country's currency and time zone."""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch, ROOT
p = Patch("245_money_leftovers")

# CountryGate: spacing from tokens (rule 16)
G = "apps/web/src/components/CountryGate.tsx"
p.replace_once(G, "import { parseCountrySettings, setCountrySettings } from '@lelelolo/types';", "import { spacing } from '@lelelolo/tokens';\nimport { parseCountrySettings, setCountrySettings } from '@lelelolo/types';")
p.replace_once(G, "<main style={{ padding: 24 }}>", "<main style={{ padding: spacing.xl }}>")

# fees
F = "apps/web/src/app/admin/fees/page.tsx"
p.replace_once(F, "import { parseMoney, formatMoney } from '@lelelolo/types';", "import { currencyLabel, parseMoney, formatMoney } from '@lelelolo/types';")
p.replace_once(F, 'label="Amount in baht"', 'label={`Amount (${currencyLabel()})`}')

# rewards
R = "apps/web/src/app/admin/rewards/page.tsx"
p.replace_once(R, "import { parseMoney } from '@lelelolo/types';", "import { currencyLabel, formatMoney, parseMoney } from '@lelelolo/types';")
p.replace_once(R, "const baht = (minor: number) => `฿${(minor / 100).toLocaleString('en-US', { minimumFractionDigits: minor % 100 === 0 ? 0 : 2, maximumFractionDigits: 2 })}`;\n", "")
cur = p._current(ROOT / R)
cur = cur.replace("baht(", "formatMoney(")
for a, b in [("rateBaht", "rateMajor"), ("setRateBaht", "setRateMajor"), ("rateSatang", "rateMinor"), ("minOrderSatang", "minOrderMinor")]:
    cur = re.sub(r"\b" + a + r"\b", b, cur)
cur = cur.replace("rewards earned before a value was set keep ฿0.", "rewards earned before a value was set keep a value of 0.")
cur = cur.replace("the apps show coins without a baht amount.", "the apps show coins without a money amount.")
cur = cur.replace('label="are worth (baht)"', 'label={`are worth (${currencyLabel()})`}')
cur = cur.replace('label="Minimum order (baht, optional)"', 'label={`Minimum order (${currencyLabel()}, optional)`}')
p._set(ROOT / R, cur)

# affiliates
AF = "apps/web/src/app/admin/affiliates/page.tsx"
p.replace_once(AF, "import { parseMoney, formatMoney } from '@lelelolo/types';", "import { currencyLabel, minorToPlain, parseMoney, formatMoney } from '@lelelolo/types';")
p.replace_once(AF, "setMinPay(String(s.min_payout_minor / 100))", "setMinPay(minorToPlain(s.min_payout_minor))")
p.replace_once(AF, "(p.gross_minor / 100).toFixed(2), (p.withholding_minor / 100).toFixed(2), (p.net_minor / 100).toFixed(2)", "minorToPlain(p.gross_minor), minorToPlain(p.withholding_minor), minorToPlain(p.net_minor)")
p.replace_once(AF, 'label="Minimum payout (baht)"', 'label={`Minimum payout (${currencyLabel()})`}')
p.replace_once(AF, 'label="Payment in baht"', 'label={`Payment (${currencyLabel()})`}')

# vendor shopfront
S = "apps/vendor/app/shopfront.tsx"
p.replace_once(S, "import { currencyLabel, emptyCouponDraft, formatMoney,", "import { currencyLabel, emptyCouponDraft, formatMoney, minorToPlain,")
p.replace_once(S, "String(c.percentOff ?? (c.amountOffMinor ?? 0) / 100), minTotalMajor: String(c.minTotalMinor / 100)", "String(c.percentOff ?? minorToPlain(c.amountOffMinor ?? 0)), minTotalMajor: minorToPlain(c.minTotalMinor)")

# billing card default
B = "apps/web/src/components/BillingSettingsCard.tsx"
p.replace_once(B, "useState('THB');", "useState('');")

# pro end of day in the Country's time zone
BK = "packages/types/src/booking.ts"
p.replace_once(BK, "export type CalendarDay =", """/** "2026-12-31" to the last second of that day in the time zone, with its offset ("2026-12-31T23:59:59+07:00"). */
export const endOfLocalDayIso = (date: string, timeZone: string = activeTimeZone()): string => {
  const offset = utcOffsetMinutes(timeZone, Date.parse(`${date}T12:00:00Z`));
  const abs = Math.abs(offset);
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${date}T23:59:59${offset < 0 ? '-' : '+'}${pad(Math.floor(abs / 60))}:${pad(abs % 60)}`;
};

export type CalendarDay =""")
head = p._current(ROOT / BK)
if "from './countrySettings'" not in head:
    p._set(ROOT / BK, "import { activeTimeZone } from './countrySettings';\n" + p._current(ROOT / BK))
PR = "apps/web/src/components/ProRoster.tsx"
p.replace_once(PR, "import { ProRosterSchema } from '@lelelolo/types';", "import { endOfLocalDayIso, ProRosterSchema } from '@lelelolo/types';")
p.replace_once(PR, "const BANGKOK_END_OF_DAY = 'T23:59:59+07:00';\n\n", "")
p.replace_once(PR, "`${date}${BANGKOK_END_OF_DAY}`", "endOfLocalDayIso(date)")
p.apply()
