"""Patch 335: Messages (the Offers thread) and the Offers page also send the Country a visitor picked, so they list the same promos as Home. Same cause as patch 331."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch('335_country_promos_messages_offers')
o = 'apps/customer/app/offers.tsx'
p.replace_once(o, "import { useApis, useAuth } from '../src/state/session';\n", "import { useCountry } from '../src/state/country';\nimport { useApis, useAuth } from '../src/state/session';\n")
p.replace_once(o, "  const { status } = useAuth();\n", "  const { status } = useAuth();\n  const { visitorCountry } = useCountry();\n")
p.replace_once(o, "account.promos()", "account.promos(visitorCountry)")
p.replace_once(o, "  }, [apis]));", "  }, [apis, visitorCountry]));")
m = 'apps/customer/app/(tabs)/messages.tsx'
p.replace_once(m, "import { useApis, useAuth, useInbox, useNotifications } from '../../src/state/session';\n", "import { useCountry } from '../../src/state/country';\nimport { useApis, useAuth, useInbox, useNotifications } from '../../src/state/session';\n")
p.replace_once(m, "  const { status } = useAuth();\n", "  const { status } = useAuth();\n  const { visitorCountry } = useCountry();\n")
p.replace_once(m, "account.promos()", "account.promos(visitorCountry)")
p.replace_once(m, "  }, [reload, apis]));", "  }, [reload, apis, visitorCountry]));")
p.replace_once('readme.txt', "the tab was blank (patch 334).\n", "the tab was blank (patch 334). Messages and Offers list the promos of the country a visitor picked, like Home (patch 335).\n")
p.apply()
