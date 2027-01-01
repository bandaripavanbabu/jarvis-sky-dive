"""Set up a repository-local Python environment. No system installs or permissions."""
import argparse
import json
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / ".runtime"
ENV = BUILD / "venv"
PYTHON = ENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
APP = BUILD / "jarvis sky dive.app"


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def mac_app():
    run("swift", "build", "--package-path", "app", "-c", "release", "--product", "FreefallApp")
    folder = Path(subprocess.check_output(
        ["swift", "build", "--package-path", "app", "-c", "release", "--show-bin-path"],
        cwd=ROOT, text=True).strip())
    contents = APP / "Contents"
    (contents / "MacOS").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(folder / "FreefallApp", contents / "MacOS/JarvisAgent")
    (contents / "MacOS/JarvisAgent").chmod(0o755)
    resources = contents / "Resources" / "Atlas"
    resources.mkdir(parents=True, exist_ok=True)
    for asset in ("index.html", "atlas.css", "atlas.js", "land.js", "depth.js", "gesture.js"):
        shutil.copyfile(ROOT / "src/freefall/atlas" / asset, resources / asset)
    info = plistlib.loads((ROOT / "app/Resources/Freefall-Info.plist").read_bytes())
    (contents / "Info.plist").write_bytes(plistlib.dumps(info))
    (BUILD / "brain.json").write_text(json.dumps({"python": str(PYTHON), "root": str(ROOT)}))
    run("/usr/bin/codesign", "--force", "--sign", "-", APP)
    run("/usr/bin/codesign", "--verify", "--strict", APP)
    print("Built", APP)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mac-app", action="store_true", help="also build the macOS menu bar app")
    parser.add_argument("--dev", action="store_true", help="include test dependencies")
    args = parser.parse_args()
    if sys.version_info[:2] not in ((3, 12), (3, 13)) or sys.maxsize <= 2**32:
        parser.error("Use 64-bit Python 3.12 or 3.13.")
    if args.mac_app and (sys.platform != "darwin" or not shutil.which("swift")):
        parser.error("--mac-app needs macOS 14+ and Swift 6.")
    if not PYTHON.exists():
        venv.create(ENV, with_pip=True)
    extras = "local-stt,voice" + (",dev" if args.dev else "")
    run(PYTHON, "-m", "pip", "install", "--disable-pip-version-check", "-e", f".[{extras}]",
        "tzdata==2025.2")
    run(PYTHON, "-m", "pip", "check")
    run(PYTHON, "jarvis.py", "--self-test")
    run(PYTHON, "-m", "freefall.cli", "run", "--help")
    if args.mac_app:
        mac_app()
    print("Ready. Run", PYTHON, "jarvis.py")


if __name__ == "__main__":
    main()
