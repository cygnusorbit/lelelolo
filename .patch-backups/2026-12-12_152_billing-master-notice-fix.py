"""Fix for patch 151: useLoad rewrites error words into generic ones, so the note was lost. The card now remembers 'no franchise' in its own state."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch
p = Patch("152_billing-master-notice-fix")
F = "apps/web/src/components/FranchiseBillingCard.tsx"
p.replace_once(F, "    if (error) return { data: null, error: error.message.includes('only franchise staff') ? { message: NO_FRANCHISE } : error };",
"""    if (error && error.message.includes('only franchise staff')) { setNoFranchise(true); return { data: null, error: null }; }
    if (error) return { data: null, error };""", done_if="setNoFranchise(true)")
p.replace_once(F, "export const FranchiseBillingCard = () => {\n  const client = getClient();\n",
 "export const FranchiseBillingCard = () => {\n  const client = getClient();\n  const [noFranchise, setNoFranchise] = useState(false);\n", done_if="const [noFranchise")
p.replace_once(F, "      {mine.error ? <Notice kind={mine.error === NO_FRANCHISE ? 'info' : 'error'}>{mine.error}</Notice> : null}",
"      {noFranchise ? <Notice kind=\"info\">{NO_FRANCHISE}</Notice> : null}\n      {mine.error ? <Notice kind=\"error\">{mine.error}</Notice> : null}", done_if="{noFranchise ?")
p.apply()
