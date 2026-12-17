"""Phase 30 / part 5: the apps list categories in the order the Master saved (categories.sort_order: groups in their order, categories in theirs)
instead of A to Z. The customer home Services tiles are the first categories in that order. Needs migration 0044 on the database first."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("159_apps-follow-category-order")
p.replace_once("apps/customer/src/data/useCatalog.ts", "client.from('categories').select('id, name, icon').order('name'),", "client.from('categories').select('id, name, icon').order('sort_order'),", done_if="select('id, name, icon').order('sort_order')")
p.replace_once("packages/supabase/src/shop.ts", "client.from('categories').select('id, name, instant_request').order('name');", "client.from('categories').select('id, name, instant_request').order('sort_order');", done_if="instant_request').order('sort_order')")
p.replace_once("packages/supabase/src/verification.ts", "required_documents, disclaimer_en, disclaimer_th, privacy_level').order('name');", "required_documents, disclaimer_en, disclaimer_th, privacy_level').order('sort_order');", done_if="privacy_level').order('sort_order')")
p.replace_once("apps/web/src/components/PromoEditor.tsx", "client.from('categories').select('id, name').order('name')", "client.from('categories').select('id, name').order('sort_order')", done_if="select('id, name').order('sort_order')")
p.apply()
