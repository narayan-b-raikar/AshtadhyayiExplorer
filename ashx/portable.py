# License: GNU General Public License v3 (GPL-3.0)

"""Where the program keeps its files. This module is the same in Ashtadhyayi Explorer and Tarkakosha Explorer.

Everything a person makes or downloads is in one folder, "data", next to the program:

    AnyFolder\\TarkakoshaExplorer\\
        TarkakoshaExplorer.exe      starts the program
        portable.txt                this is a portable copy (it is not there in an installed one)
        ...                         the files of the program; a new version replaces them
        data\\                       the settings, notes, bookmarks, downloaded texts, indexes, the error log

A portable copy (portable.txt is next to the program) never keeps anything outside its own folder: when the folder
cannot be written it says so instead of using another place. An installed copy goes on in %APPDATA% then, as before.
program.txt in the data folder has the name of the program, so that two programs that were put into one folder do not
write into each other's files.
"""

import json
import os
import shutil
import sys
import time
from pathlib import Path

from . import FOLDER, NAME

MARK = "portable.txt"
OWNER = "program.txt"
UNFINISHED = "copying.txt"
# what a person made: it is copied first, and the copy counts only when all of it is there
OWN = ("private", "private-removed", "backups", "userdata.json", "settings.json")
# what can be downloaded or made again: left out when there is no room for it
AGAIN = ("textdata", "own-repository", "vidyut", "verbindex.bin", "koshaindex.db")
SPARE = 200_000_000              # bytes that stay free on the disk


def programDir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def isPortable():
    return (programDir() / MARK).is_file()


def writable(folder):
    """Whether files can be made in folder (a virus scanner can refuse it for a moment: it is tried again)."""
    for turn in range(3):
        try:
            folder.mkdir(parents=True, exist_ok=True)
            probe = folder / f".write-test-{os.getpid()}"
            probe.write_text("x", encoding="utf-8")
            probe.unlink()
            return True
        except OSError:
            time.sleep(0.1 * (turn + 1))
    return False


def _ours(folder):
    """Whether the data folder belongs to this program, not to another one that is in the same folder."""
    try:
        return (folder / OWNER).read_text(encoding="utf-8").strip() == NAME
    except (OSError, UnicodeDecodeError):
        return True                         # it is new, or from a version that did not write its name


def sign(folder):
    """Write the name of the program into its data folder."""
    try:
        if not (folder / OWNER).exists():
            (folder / OWNER).write_text(NAME + "\n", encoding="utf-8")
    except OSError:
        pass


def besideProgram():
    folder = programDir() / "data"
    return folder if _ours(folder) else programDir() / f"data-{FOLDER}"


def roaming():
    return Path(os.environ.get("APPDATA") or Path.home()) / FOLDER


def choose(override=None):
    """The data folder. Of a portable copy it is always the one next to the program, writable or not."""
    if override:
        return Path(override)
    folder = besideProgram()
    if isPortable() or writable(folder):
        return folder
    return roaming()


def inTemporaryFolder():
    """Whether a portable copy was opened from inside the zip file: it is then in a folder that is soon deleted."""
    places = [os.environ.get(name) for name in ("TEMP", "TMP")] if isPortable() else []
    try:
        return any(place and programDir().is_relative_to(Path(place).resolve()) for place in places)
    except OSError:
        return False


# ----- the data of another copy on this computer -----

def hasOwn(folder):
    """Whether there is something in this data folder that a person made."""
    folder = Path(folder)
    if any((folder / name).is_file() for name in ("settings.json", "userdata.json")):
        return True
    return (folder / "private").is_dir() and any(p.is_file() for p in (folder / "private").rglob("*"))


def isNew(folder):
    """Whether this copy starts for the first time (or the copying of an earlier start broke off)."""
    return (folder / UNFINISHED).exists() or not hasOwn(folder)


def _installed():
    """The folder that the installer wrote down, or None. The registry is only read."""
    if sys.platform != "win32":
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"Software\\{FOLDER}") as key:
            return Path(winreg.QueryValueEx(key, "InstallDir")[0])
    except OSError:
        return None


def others(folder):
    """The data folders of the other copies of this program on this computer, the one used last first."""
    places = [roaming()]
    if _installed():
        places.append(_installed() / "data")
    if os.environ.get("LOCALAPPDATA"):
        places.append(Path(os.environ["LOCALAPPDATA"]) / "Programs" / FOLDER / "data")
    found = []
    for place in places:
        try:
            if hasOwn(place) and _ours(place) and place.resolve() != Path(folder).resolve() \
                    and place.resolve() not in [f.resolve() for f in found]:
                found.append(place)
        except OSError:
            pass
    return sorted(found, key=_changed, reverse=True)


def dataIn(folder):
    """The data folder in a folder that a person chose: the folder of the program or the data folder itself. None when
    there is nothing of this program."""
    folder = Path(folder)
    for place in (folder / f"data-{FOLDER}", folder / "data", folder):
        if hasOwn(place) and _ours(place):
            return place
    return None


def _changed(folder):
    times = [(folder / name).stat().st_mtime for name in ("settings.json", "userdata.json") if (folder / name).is_file()]
    return max(times, default=0)


def counts(folder):
    """(notes, bookmarks, private files) in a data folder."""
    try:
        stored = json.loads((Path(folder) / "userdata.json").read_text(encoding="utf-8"))
        notes, marks = len(stored.get("notes") or {}), len(stored.get("bookmarks") or [])
    except (OSError, ValueError, AttributeError, TypeError):
        notes = marks = 0
    private = Path(folder) / "private"
    return notes, marks, sum(1 for p in private.rglob("*") if p.is_file()) if private.is_dir() else 0


def bring(source, target):
    """Copy the data of another copy into the new data folder of this one. Nothing in source is changed, and nothing
    that is in target already is replaced. Returns the names that were left out (they can be downloaded or made again).
    An OSError means that what the person made could not be copied; the next start asks again."""
    source, target = Path(source), Path(target)
    target.mkdir(parents=True, exist_ok=True)
    (target / UNFINISHED).write_text(str(source), encoding="utf-8")
    for name in OWN:
        _copy(source / name, target / name)
    (target / UNFINISHED).unlink()
    left = []
    for name in AGAIN:
        try:
            if _size(source / name) + SPARE > shutil.disk_usage(target).free:
                left.append(name)
            else:
                _copy(source / name, target / name)
        except OSError:
            left.append(name)
    return left


def _copy(source, target):
    """One file or folder, under another name until it is whole."""
    if not source.exists():
        return
    if target.is_dir() and not any(target.iterdir()):
        target.rmdir()
    if target.exists():
        return
    part = target.with_name(target.name + ".copying")
    _remove(part)
    try:
        if source.is_dir():
            shutil.copytree(source, part, ignore=shutil.ignore_patterns("*.tmp"))
        else:
            shutil.copy2(source, part)
        for turn in range(12):
            try:
                part.rename(target)
                break
            except PermissionError:          # a virus scanner reads the new files
                if turn == 11:
                    raise
                time.sleep(0.1 * (turn + 1))
    finally:
        _remove(part)


def _remove(path):
    if path.is_dir():
        shutil.rmtree(path, ignore_errors=True)
    elif path.exists():
        path.unlink()


def _size(path):
    if path.is_dir():
        return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    return path.stat().st_size if path.exists() else 0


# ----- files that libraries make by themselves -----

def keepCaches(folder):
    """pywin32 writes the description of a screen reader's or a voice's interface into the temporary folder of Windows;
    here it goes into the data folder. Before the first speech."""
    if sys.platform != "win32":
        return
    try:
        import win32com
        path = str(Path(folder) / "cache" / "gen_py")
        os.makedirs(path, exist_ok=True)
        win32com.__gen_path__ = path
        if "win32com.gen_py" in sys.modules:
            sys.modules["win32com.gen_py"].__path__ = [path]
    except (ImportError, OSError):
        pass
