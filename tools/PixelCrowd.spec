from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_submodules

root = Path(SPECPATH).parent
version = next(l.split('"')[1] for l in (root / "crowd/api.py").read_text().splitlines() if l.startswith("VERSION"))
data, files, packages = [(str(root / "crowd/web"), "crowd/web"), (str(root / "ui/fonts.txt"), ".")], [], []
for p in ("pyrekordbox", "sqlcipher3", "construct", "bidict", "catap"):
    d, b, h = collect_all(p)
    data += d; files += b; packages += h
packages += collect_submodules("crowd") + collect_submodules("sqlalchemy.dialects.sqlite")
packages += ["keyring.backends.macOS", "webview.platforms.cocoa", "PyObjCTools.AppHelper", "Quartz", "ApplicationServices", "HIServices", "CoreAudio", "CoreMIDI", "AVFoundation"]

a = Analysis([str(root / "run_crowd.py")], pathex=[str(root)], hiddenimports=packages, datas=data, binaries=files,
             excludes=["tkinter", "pytest", "PIL", "matplotlib"])
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="Pixel Crowd", console=False)
app = BUNDLE(COLLECT(exe, a.binaries, a.datas, name="Pixel Crowd"), name="Pixel Crowd.app", icon=str(root / "tools/PixelCrowd.icns"),
             bundle_identifier="io.github.xvgordy.pixelcrowd",
             info_plist={"CFBundleDisplayName": "Pixel Crowd", "CFBundleShortVersionString": version, "NSHighResolutionCapable": True, "LSMinimumSystemVersion": "14.2",
                         "LSApplicationCategoryType": "public.app-category.music",
                         "NSAudioCaptureUsageDescription": "The crowd listens to what rekordbox plays, so it can react to your set.",
                         "NSMicrophoneUsageDescription": "The crowd can listen through the microphone when you choose that instead of rekordbox.",
                         "NSAppleEventsUsageDescription": "Pixel Crowd brings rekordbox forward to load a song you chose."})
