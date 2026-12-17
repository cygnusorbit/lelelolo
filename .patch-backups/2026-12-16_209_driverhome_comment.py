import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("209_driverhome_comment")
p.replace_once("apps/vendor/src/components/DriverHome.tsx",
 "Their jobs appear here once the vendor can Assign orders (next phase). */",
 "Only the orders the vendor Assigned to them appear here (the database shows a driver nothing else). */")
p.apply()
