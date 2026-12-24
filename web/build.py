"""Build the browser version of the game into build/web/.

    python -m pip install -r web/requirements.txt
    python web/build.py            build only
    python web/build.py --serve    build, then play at http://127.0.0.1:8000
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
STAGE = os.path.join(BUILD, "tiny-ecosystem")       # only what the game needs, so no .venv, tests or exports
OUT = os.path.join(BUILD, "web")
FILES = ["main.py", "config.py", "version.py", "defaults.json"]
FOLDERS = ["assets", "gameplay", "graphics", "simulation", "ui"]


# pygbag's page assumes a 16:9 game and a grey background; make it match ours. (old text, new text)
PAGE_FIXES = [
    # without minimum-scale a phone zooms out after it is turned, and the game no longer fits
    ('<meta name="viewport" content="width=device-width, initial-scale=1.0">',
     '<meta name="viewport" content="width=device-width, initial-scale=1, minimum-scale=1">'),
    ('<meta name="viewport" content="height=device-height, initial-scale=1.0">\n', ""),
    ("fb_ar   :  1.77", "fb_ar   :  1.6"),
    ('body.style.background = "#7f7f7f"', 'body.style.background = "#c4ceb0"'),
    ("background-color:powderblue", "background-color:#c4ceb0"),
    ("background: green;", "background: #f7f0e2; border-radius: 12px; font-family: sans-serif;"),
    ("canvas.emscripten {", "canvas.emscripten {\n            outline: none;"),
    ("        body {\n", "        html, body { touch-action: none; overscroll-behavior: none; overflow: hidden; }\n"
     "        #turn { display: none; }\n"
     "        @media (orientation: landscape) and (max-height: 500px) and (pointer: coarse) {\n"
     "            #turn { display: flex; align-items: center; justify-content: center; position: fixed; inset: 0;\n"
     "                    z-index: 9999999; background: #c4ceb0; color: #3c322a; font: bold 22px sans-serif; }\n"
     "        }\n        body {\n"),
    ('<div id="infobox">', '<div id="turn">Turn your phone upright to play</div>\n    <div id="infobox">'),
    ("color: blue;", "color: #3c322a;"),
    ("Loading, please wait ...", "Growing the meadow... the first visit can take a little while."),
]


def fix_page(path: str) -> None:
    with open(path, encoding="utf-8") as f:
        page = f.read()
    for old, new in PAGE_FIXES:
        if old not in page:
            raise SystemExit("pygbag's page template changed: %r not found, update PAGE_FIXES" % old)
        page = page.replace(old, new)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)


def main() -> int:
    for folder in (STAGE, OUT):
        shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(STAGE)
    for name in FILES:
        shutil.copy2(os.path.join(ROOT, name), STAGE)
    for name in FOLDERS:
        shutil.copytree(os.path.join(ROOT, name), os.path.join(STAGE, name),
                        ignore=shutil.ignore_patterns("__pycache__"))
    subprocess.run([sys.executable, "-m", "pygbag", "--build", "--ume_block", "0", "--title", "Tiny Ecosystem",
                    "--width", "1280", "--height", "800", STAGE], check=True)
    shutil.copytree(os.path.join(STAGE, "build", "web"), OUT, dirs_exist_ok=True)
    fix_page(os.path.join(OUT, "index.html"))
    print("built", OUT)
    if "--serve" in sys.argv[1:]:
        # not "localhost": on that name pygbag looks for its files on this computer, and the page stays blank
        print("play at http://127.0.0.1:8000  (Ctrl+C to stop)")
        subprocess.run([sys.executable, "-m", "http.server", "8000", "--bind", "127.0.0.1", "--directory", OUT])
    return 0


if __name__ == "__main__":
    sys.exit(main())
