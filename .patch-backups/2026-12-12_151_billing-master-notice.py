"""The Plan and billing card asked the database for a franchise plan even when the signed-in person is the Master (who has no franchise). The database
correctly refuses ('only franchise staff…', HTTP 400), which showed as a red error. Now that answer is shown as a plain note, and real errors stay red."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch
p = Patch("151_billing-master-notice")
p.superseded_if('apps/web/src/components/FranchiseBillingCard.tsx', 'setNoFranchise(true)', "152")
F = "apps/web/src/components/FranchiseBillingCard.tsx"
p.replace_once(F, "    if (error) return { data: null, error };\n    const parsed = MyFranchiseBillingSchema",
"    if (error) return { data: null, error: error.message.includes('only franchise staff') ? { message: NO_FRANCHISE } : error };\n    const parsed = MyFranchiseBillingSchema", done_if="NO_FRANCHISE } : error")
p.replace_once(F, "const day = (iso: string) => iso.slice(0, 10);\n",
"const day = (iso: string) => iso.slice(0, 10);\n/** The database's answer for someone who is not franchise staff (for example the Master). */\nconst NO_FRANCHISE = 'This login has no franchise, so there is no franchise plan to show. Sign in as franchise staff to see it.';\n", done_if="const NO_FRANCHISE")
p.replace_once(F, "      {mine.error ? <Notice kind=\"error\">{mine.error}</Notice> : null}",
"      {mine.error ? <Notice kind={mine.error === NO_FRANCHISE ? 'info' : 'error'}>{mine.error}</Notice> : null}", done_if="mine.error === NO_FRANCHISE")
p.apply()
