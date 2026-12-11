import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("profile-photo-square")

# Profile photo: circle -> square with rounded corners, matching the photo thumbnails in packages/ui/src/TrackingViews.tsx.
p.replace_once(
    "apps/vendor/app/profile.tsx",
    'source={{ uri: photoShown }} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.pill }} />',
    'source={{ uri: photoShown }} style={{ width: sizes.avatar, height: sizes.avatar, borderRadius: radius.md }} />',
)

p.apply()
