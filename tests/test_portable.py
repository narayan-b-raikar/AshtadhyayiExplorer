# The data folder of a portable and of an installed copy, and copying from one to the other (without a window).
#     python tests/test_portable.py
import builtins
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
builtins.__dict__.setdefault("_", lambda text: text)
PACKAGE = next(p.parent.name for p in ROOT.glob("*/portable.py"))
portable = __import__(f"{PACKAGE}.portable", fromlist=["portable"])
appstate = __import__(f"{PACKAGE}.appstate", fromlist=["appstate"])
backup = __import__(f"{PACKAGE}.backup", fromlist=["backup"])
FOLDER, NAME = portable.FOLDER, portable.NAME

failures = []


def check(condition, what):
    print(("ok   " if condition else "FAIL ") + what, flush=True)
    if not condition:
        failures.append(what)


def tree(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in Path(folder).rglob("*") if p.is_file()}


def fill(folder, text="ನನ್ನ ಟಿಪ್ಪಣಿ", place="a/1"):
    """The data folder of a copy that was used."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "settings.json").write_text(json.dumps({"script": "kannada", "lastPath": "x"}), encoding="utf-8")
    (folder / "userdata.json").write_text(json.dumps({
        "bookmarks": [{"path": place, "title": "t"}], "notes": {place: {"title": "t", "text": text}}}), encoding="utf-8")
    (folder / "backups").mkdir(exist_ok=True)
    (folder / "backups" / "userdata-2026-12-01.json").write_text("{}", encoding="utf-8")
    (folder / "textdata" / "a").mkdir(parents=True, exist_ok=True)
    (folder / "textdata" / "a" / "x.json.gz").write_bytes(b"123")
    (folder / "errors.log").write_text("old", encoding="utf-8")


base = Path(tempfile.mkdtemp()).resolve()
program = base / "ನನ್ನ ಪುಸ್ತಕಗಳು" / FOLDER
program.mkdir(parents=True)
os.environ["APPDATA"] = str(base / "roaming")
os.environ["LOCALAPPDATA"] = str(base / "local")
os.environ["TEMP"] = os.environ["TMP"] = str(base / "temp")
portable.programDir = lambda: program
portable._installed = lambda: None

# where the data is
check(portable.choose() == program / "data", "an installed copy keeps its data next to the program")
real = portable.writable
portable.writable = lambda folder: False
check(portable.choose() == base / "roaming" / FOLDER, "or in APPDATA when that cannot be written, as before")
(program / "portable.txt").write_text("x")
check(portable.choose() == program / "data", "a portable copy never leaves its folder")
portable.writable = real
check(portable.choose("D:/x") == Path("D:/x"), "--data goes before everything")
check(not portable.inTemporaryFolder(), "a folder of one's own is not the temporary folder")
os.environ["TEMP"] = str(base)
check(portable.inTemporaryFolder(), "a copy opened from inside the zip is noticed")
os.environ["TEMP"] = str(base / "temp")
data = program / "data"
data.mkdir(exist_ok=True)
portable.sign(data)
check(portable.choose() == data, "its own data folder is known again")
(data / "program.txt").write_text("Another Explorer\n")
check(portable.choose() == program / f"data-{FOLDER}", "the data folder of another program is not used")
shutil.rmtree(data)

# the first start
check(portable.isNew(data) and portable.others(data) == [], "nothing to copy on a new computer")
old = base / "roaming" / FOLDER
fill(old)
check(portable.others(data) == [old], "the data in APPDATA is found")
newer = base / "local" / "Programs" / FOLDER / "data"
fill(newer, place="b/2")
os.utime(newer / "userdata.json", (4e9, 4e9))
check(portable.others(data) == [newer, old], "the copy used last is the first")
before = tree(base / "local"), tree(base / "roaming")
left = portable.bring(newer, data)
check(left == [] and not portable.isNew(data), "it is copied")
check((tree(base / "local"), tree(base / "roaming")) == before, "the other copies are as they were")
mine = tree(data)
check(all(mine.get(k) == v for k, v in tree(newer).items() if k != "errors.log"), "every file is the same")
check(portable.counts(data) == (1, 1, 0), "one note and one bookmark")
(data / "userdata.json").write_text('{"notes": {}, "bookmarks": []}')
portable.bring(old, data)
check((data / "userdata.json").read_text() == '{"notes": {}, "bookmarks": []}', "what is there is never replaced")

# a copying that breaks off
third = base / "third" / "data"
copy = portable._copy


def broken(source, target):
    if target.name == "userdata.json":
        raise OSError("the USB drive was taken out")
    copy(source, target)


portable._copy = broken
try:
    portable.bring(newer, third)
    check(False, "a break is told")
except OSError:
    check(portable.isNew(third), "after a break the next start asks again")
portable._copy = copy
portable.bring(newer, third)
check(not portable.isNew(third) and portable.counts(third) == (1, 1, 0), "and then all of it comes")
check(not [p for p in tree(third) if ".copying" in p or p.endswith("copying.txt")], "nothing half is left")
space = portable.shutil.disk_usage
portable.shutil.disk_usage = lambda path: type("U", (), {"free": 1000})
fourth = base / "fourth" / "data"
check("textdata" in portable.bring(newer, fourth) and portable.counts(fourth) == (1, 1, 0),
      "on a full disk the notes come and the downloaded texts are left out")
portable.shutil.disk_usage = space

# from another copy later: both notes stay
appstate.init(data, bundledFolder=base / "no-texts")
appstate.userdata.setNote("a/1", "t", "ಇಲ್ಲಿಯ ಟಿಪ್ಪಣಿ")
check(portable.dataIn(old.parent / FOLDER) == old and portable.dataIn(newer.parent) == newer, "the folder can be chosen either way")
check(portable.dataIn(base / "temp") is None, "a folder without data is refused")
before = tree(old)
came = backup.fromCopy(old)
note = appstate.userdata.note("a/1")
check(came[0] == 1 and "ಇಲ್ಲಿಯ ಟಿಪ್ಪಣಿ" in note and "ನನ್ನ ಟಿಪ್ಪಣಿ" in note, "a note on the same place has both texts")
check(tree(old) == before, "and the other copy is as it was")
check(list((data / "backups").glob("before-*.zip")), "what was here is kept in a backup")

# a damaged file
appstate.userdata.keepCopy()
(data / "userdata.json").write_text('{"notes": {"a')
again = appstate.UserData(data)
check("ಇಲ್ಲಿಯ ಟಿಪ್ಪಣಿ" in again.note("a/1"), "a damaged notes file goes on from the copy of the day")
check((data / "userdata.damaged.json").exists(), "and the damaged file is kept")

shutil.rmtree(base, ignore_errors=True)
print(f"{len(failures)} failed: {failures}" if failures else "All passed.")
sys.exit(1 if failures else 0)
