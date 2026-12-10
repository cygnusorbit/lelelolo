import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("photo-camera-fallback-no-stuck")

OLD_CAM = """  if (cam.granted) {
    const res = await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.7 });
    return res.canceled ? null : res.assets?.[0]?.uri ?? null;
  }
  return pickFromLibrary();
"""
NEW_CAM = """  if (cam.granted) {
    try {
      const res = await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.7 });
      return res.canceled ? null : res.assets?.[0]?.uri ?? null;
    } catch {
      // No camera on this device (for example a Simulator): use the photo library instead of failing.
      return pickFromLibrary();
    }
  }
  return pickFromLibrary();
"""
for app in ("vendor", "customer"):
    p.replace_once(f"apps/{app}/src/state/device.ts", OLD_CAM, NEW_CAM)

# The chat must never stay stuck on "Sending..." if picking or uploading throws.
p.replace_once(
    "packages/ui/src/ChatThread.tsx",
    """    setBusy(true); setError(null);
    const uri = await pickPhoto();
    const problem = uri ? await onSendPhoto(uri) : null;
    setBusy(false);
    if (problem) setError(problem);
""",
    """    setBusy(true); setError(null);
    try {
      const uri = await pickPhoto();
      const problem = uri ? await onSendPhoto(uri) : null;
      if (problem) setError(problem);
    } catch {
      setError('The photo could not be sent. Try again.');
    } finally {
      setBusy(false);
    }
""",
)

# Same guard for the vendor's order photos (the "uploading" flag could stay on).
p.replace_once(
    "apps/vendor/app/orders/[id].tsx",
    """    setUploading(true); setProblem(null);
    const uri = await choosePhoto();
    if (!uri) { setUploading(false); setProblem('No photo was added'); return; }
    const here = await currentPosition();
    const r = await apis.photos.uploadOrderPhoto(order.id, kind, uri, here);
    setUploading(false);
    setProblem(r.ok ? null : r.message);
    await Promise.all([reload(), reloadPhotos()]);
""",
    """    setUploading(true); setProblem(null);
    try {
      const uri = await choosePhoto();
      if (!uri) { setProblem('No photo was added'); return; }
      const here = await currentPosition();
      const r = await apis.photos.uploadOrderPhoto(order.id, kind, uri, here);
      setProblem(r.ok ? null : r.message);
    } catch {
      setProblem('The photo could not be added. Try again.');
    } finally {
      setUploading(false);
    }
    await Promise.all([reload(), reloadPhotos()]);
""",
)
p.apply()
