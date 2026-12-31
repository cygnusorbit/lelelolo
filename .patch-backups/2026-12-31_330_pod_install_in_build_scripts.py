"""Patch 330: the four build scripts refresh the iOS packages before building. After npm install a package can move between apps/<app>/node_modules
and the shared node_modules; expo prebuild does not notice, so Xcode looked for a file that was no longer there."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch('330_pod_install_in_build_scripts')
for f in ('dev-customer.sh', 'dev-vendor-build.sh', 'dev-store-build.sh', 'dev-driver-build.sh'):
    p.replace_once('scripts/' + f, 'npx expo prebuild --platform ios\nexec ',
        'npx expo prebuild --platform ios\n# npm install can move a package to another node_modules folder; this points the iOS project at the place where it is now.\n(cd ios && LANG=en_US.UTF-8 pod install)\nexec ')
p.replace_once('readme.txt', '  == Unreleased (goes into the next major push) ==\n',
    '  == Unreleased (goes into the next major push) ==\n  2026-12-31  Build scripts of the four apps refresh the iOS packages before building, so a build no longer stops after npm install moved a package (patch 330).\n', done_if='(patch 330)')
p.apply()
