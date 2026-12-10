import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("web-port-3001")
p.replace_once("apps/web/package.json", '"dev": "next dev",', '"dev": "next dev -p 3001",')
p.replace_once("apps/web/package.json", '"start": "next start",', '"start": "next start -p 3001",')
p.apply()
