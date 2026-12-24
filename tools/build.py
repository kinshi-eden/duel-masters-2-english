"""build.py [NAME] [--release]     Duel Masters 2 English build (default NAME = DM2_EN)
Japanese ROM + translation -> build/NAME.gba (16 MB) + build/NAME.bps
 1. build_font*.py     English fonts -> build/en_font.bin, en_widths.bin, en_font8.bin, en_vwf8.bin, ...
 2. rewrap_panels.py   translation/dm2_panels_rewrap.txt; merge.py: translation/*.txt (zz_dm3_import.txt first)
                       + script_jp/ -> script_en/
 3. insert.py          text into 0x800000-0xBFFFFF of the expanded ROM, card-text scroll limits
 4. armips vwf.asm     VWF code and fonts at 0x08F00000, renderer hooks
 5. graphics steps     menu_gfx.py (side-menu labels), title_gfx.py (screen title bars); moved graphics go to
                       0xC00000-0xEFFFFF (gfxcore.find_free)
 6. NAME.bps           patch from the Japanese ROM (checked by applying it)
With --release it also writes the release files: the IPS, README.txt and zip in release/ and the checksums in README.md.
Only for DM2_EN, and only with the title logo picture analysis/title/logo_en.png (not in the repository): without it
the ROM has the fallback logo and is not the release. Without --release only build/ and the generated texts (script_en/,
translation/dm2_panels_rewrap.txt) are written.
Input: "Duel Masters 2 - Kirifuda Shoubu Ver. (Japan).gba" (8,388,608 bytes, CRC32 4D6A5E1D) in the project folder
(dm2.gba there is accepted as well). All steps run isolated (python -I, no extra packages)."""
import sys, os, subprocess, re, zlib
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); OUT = os.path.join(B, "build")
sys.path.insert(0, T)
release = "--release" in sys.argv[1:]; args = [a for a in sys.argv[1:] if a != "--release"]
name = args[0] if args else "DM2_EN"
if not re.fullmatch(r"[A-Za-z0-9_]+", name): raise SystemExit("build name: letters, digits and _ only")
if name.lower() == "dm2_en" and name != "DM2_EN":       # Windows file names ignore case: would overwrite the release build
    raise SystemExit("build name %r is the release build's name in other case" % name)
if release and name != "DM2_EN": raise SystemExit("--release is for the build DM2_EN only")
if release and not os.path.exists(os.path.join(B, "analysis", "title", "logo_en.png")):
    raise SystemExit("--release needs the title logo picture analysis/title/logo_en.png: without it the ROM is not the release")
CRC = 0x4D6A5E1D
ROM = None
for cand in ("Duel Masters 2 - Kirifuda Shoubu Ver. (Japan).gba", "dm2.gba"):
    p = os.path.join(B, cand)
    if os.path.exists(p) and os.path.getsize(p) == 8388608 and zlib.crc32(open(p, "rb").read()) & 0xffffffff == CRC:
        ROM = p; break
if not ROM: raise SystemExit("no Japanese ROM (8,388,608 bytes, CRC32 4D6A5E1D) in %s" % B)
os.makedirs(OUT, exist_ok=True)
final = os.path.join(OUT, name + ".gba"); patch = os.path.join(OUT, name + ".bps"); text_rom = os.path.join(OUT, name + ".text.gba")
for f in (final, patch, text_rom, os.path.join(OUT, name + ".ips")):
    if os.path.exists(f): os.remove(f)
def run(*args, **kw):
    subprocess.run([sys.executable, "-I"] + list(args), check=True, **kw)
run(os.path.join(T, "build_font.py"), ROM, OUT, stdout=subprocess.DEVNULL)
run(os.path.join(T, "build_font8.py"), ROM, OUT, stdout=subprocess.DEVNULL)
run(os.path.join(T, "build_font_vwf8.py"), OUT, stdout=subprocess.DEVNULL)
run(os.path.join(T, "rewrap_panels.py"), stdout=subprocess.DEVNULL)      # deck panels at 216 px with DM2's widths
run(os.path.join(T, "merge.py"), stdout=subprocess.DEVNULL)
run(os.path.join(T, "insert.py"), ROM, os.path.join(B, "script_en"), text_rom)
run(os.path.join(T, "listfont_gfx.py"), "--pool", os.path.join(OUT, "list_pool.bin"))      # slots for vwf.asm list_row
run(os.path.join(T, "listtype.py"), ROM, os.path.join(OUT, "list_c.bin"))      # race / spell text for table C
run(os.path.join(T, "decklib.py"), os.path.join(OUT, "decklib.asm"))           # bounded Deck Library strings
run(os.path.join(T, "pwtable.py"), ROM, os.path.join(OUT, "pwtable.asm"))     # passwords: originals + English
r = subprocess.run([os.path.join(T, "armips", "armips.exe"), "vwf.asm", "-strequ", "IN", text_rom, "-strequ", "OUT", final],
                   cwd=T, capture_output=True, text=True)
print(r.stdout, r.stderr)
if r.returncode: raise SystemExit("armips failed")
os.remove(text_rom)
import shutil
shutil.copyfile(final, os.path.join(OUT, name + ".nogfx.gba"))     # text + code only: input for testing single steps
# graphics steps (each edits the ROM in place)
STEPS = ["menu_gfx.py", "boot_gfx.py", "title_gfx.py", "logo_gfx.py", "titlemenu_gfx.py", "win_gfx.py", "bracket_gfx.py", "deck_gfx.py", "objtext_gfx.py", "strigger_gfx.py", "shop_gfx.py", "rivals_gfx.py", "pstatus_gfx.py", "link_gfx.py", "controls_gfx.py", "rivalsel_gfx.py", "tutcard_gfx.py", "panel_gfx.py", "banner_gfx.py", "status_gfx.py", "nameentry_gfx.py", "listfont_gfx.py", "cardface_gfx.py", "lessoncard_gfx.py", "lessondetail_gfx.py", "trade_gfx.py", "leftover_gfx.py"]
for st in STEPS: run(os.path.join(T, st), final)
import insert, bps_any
src = open(ROM, "rb").read(); dst = open(final, "rb").read()
p = insert.bps(src, dst)
assert bps_any.apply(src, p) == dst, "patch check failed"
open(patch, "wb").write(p)
import make_ips                       # the release patch: IPS, for any patcher (checked by applying it)
ips_path = os.path.join(OUT, name + ".ips"); ips = make_ips.make(src, dst)
assert make_ips.apply(src, ips) == dst, "IPS check failed"
open(ips_path, "wb").write(ips)
print("built %s (CRC32 %08X), %s (%d bytes) and %s (%d bytes)" % (final, zlib.crc32(dst) & 0xffffffff, ips_path, len(ips), patch, len(p)))
if release:                           # release folder: the IPS under its release name + README.txt, zipped
    import zipfile, update_docs
    REL = os.path.join(B, "release")
    texts = update_docs.render(dst)    # the READMEs with this ROM's checksums
    ips_rel, zip_rel = os.path.join(REL, "Duel Masters 2 (English).ips"), os.path.join(REL, "Duel Masters 2 (English).zip")
    # the zip is the release (README.md points there): built complete as .tmp and put in place first; a failure before
    # that changes nothing.
    with zipfile.ZipFile(zip_rel + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(ips_path, "Duel Masters 2 (English).ips")
        z.writestr("README.txt", texts[update_docs.FILES[1]].encode("utf-8"))
    # the loose copies: both staged first, then replaced one right after the other (README.md last)
    readme_rel = os.path.join(B, update_docs.FILES[1])
    shutil.copyfile(ips_path, ips_rel + ".tmp")
    with open(readme_rel + ".tmp", "w", encoding="utf-8", newline=update_docs.newline(readme_rel)) as h: h.write(texts[update_docs.FILES[1]])
    os.replace(zip_rel + ".tmp", zip_rel)
    os.replace(ips_rel + ".tmp", ips_rel); os.replace(readme_rel + ".tmp", readme_rel)
    update_docs.write({update_docs.FILES[0]: texts[update_docs.FILES[0]]})
    print("release: %s (CRC32 %s MD5 %s SHA-1 %s in the READMEs)" % ((zip_rel,) + update_docs.sums(dst)))
elif name == "DM2_EN": print("release/ and the READMEs are unchanged (build.py --release writes them)")
