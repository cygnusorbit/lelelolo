import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("changelog-photo-fallback")
p.replace_once(
    "readme.txt",
    "  2026-12-10  Record test results: checklist steps 1-13 pass in the Simulator\n  == 0.0.4 (released 2026-12-10) ==\n",
    "  2026-12-10  Record test results: checklist steps 1-13 pass in the Simulator\n"
    "  2026-12-10  Fix: the chat Photo button stuck on \"Sending...\" when the device has no camera (for example the Simulator). choosePhoto now falls back to the photo library if the camera fails to open, ChatThread and the vendor order photo flow always reset their busy flags (try/finally), and the person sees a short error instead.\n"
    "  2026-12-10  Fix photo and chat failures without a camera\n"
    "  == 0.0.4 (released 2026-12-10) ==\n",
)
p.apply()
