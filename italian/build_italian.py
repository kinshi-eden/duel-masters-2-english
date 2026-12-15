"""build_italian.py      (python italian/build_italian.py)
Builds the Italian ROM and patch. Copies this repository to build/italian/ (ignored by git), puts the Italian files of
this folder (translation/, tools/) over the English ones and runs the normal build there.
Needs the same things as the English build (see the README): the Japanese ROM in the repository root and armips."""
import os, sys, shutil, subprocess
I = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(I); O = os.path.join(B, "build", "italian")
ROMS = ("dm2.gba", "Duel Masters 2 - Kirifuda Shoubu Ver. (Japan).gba")
def run(*a, cwd=O): subprocess.run([sys.executable, *a], cwd=cwd, check=True, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
if os.path.isdir(O): shutil.rmtree(O)
os.makedirs(O)
for d in ("tools", "translation", "script_en", "script_jp", "analysis"):
    if os.path.isdir(os.path.join(B, d)):
        shutil.copytree(os.path.join(B, d), os.path.join(O, d), ignore=shutil.ignore_patterns("__pycache__", "mgba*", "psp"))
os.makedirs(os.path.join(O, "build"), exist_ok=True)
for d in ("tools", "translation", "build"):
    if os.path.isdir(os.path.join(I, d)): shutil.copytree(os.path.join(I, d), os.path.join(O, d), dirs_exist_ok=True)
for f in os.listdir(B):
    if f.lower().endswith(".gba"): shutil.copyfile(os.path.join(B, f), os.path.join(O, f))
rom = next((f for f in ROMS if os.path.exists(os.path.join(O, f))), None)
if not rom: raise SystemExit("put your Japanese ROM in the repository root as " + " or ".join(ROMS))
if not os.path.isdir(os.path.join(O, "script_jp")): run("-I", "tools/extract.py", rom, "script_jp")
run("-I", "tools/build.py", "DM2_IT")
print("Italian build:", os.path.join(O, "build"))
