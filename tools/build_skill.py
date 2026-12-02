"""Build dist/frimdata.zip, ready to upload to Claude (Settings > Capabilities > Skills).

Run from the repo root:  python tools/build_skill.py
"""

import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "frimdata")
DIST = os.path.join(ROOT, "dist")
SKIP_DIRS = {"__pycache__", ".pytest_cache"}


def main() -> None:
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, "frimdata.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for folder, dirs, files in os.walk(SKILL):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                if name.endswith(".pyc"):
                    continue
                full = os.path.join(folder, name)
                zf.write(full, os.path.join("frimdata", os.path.relpath(full, SKILL)))
    print(f"Built {out} ({os.path.getsize(out) / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
