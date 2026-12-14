# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""State of the running program: folders, settings, bookmarks, study notes and the text data.

Portable: settings, bookmarks, notes and downloaded data updates are kept in a "data" folder next to
the program; %APPDATA%\\AshtadhyayiExplorer when that folder cannot be written (Program Files).
"""

import datetime
import json
import os
import sys
import threading
from pathlib import Path

from . import datastore

dataDir = None
settings = None
userdata = None
store = None

DEFAULTS = {
    "language": "en",           # en or sa: the language of menus and messages
    "script": "devanagari",     # the script the texts are shown in
    "westernDigits": True,      # numbers such as 1.1.1 in 0-9
    "rememberPlace": True,      # open where you left off
    "lastPath": "",
    "speakOnOpen": True,        # say the name of a folder and its first line when it opens
    "fontSize": 12,
    "lookupHistory": [],        # the words looked up in the dictionaries, the newest first
    "dictionaries": {},         # {name: True or False}: dictionaries turned on or off in Settings
    "checkUpdatesAtStart": True,  # look for new texts of ashtadhyayi.com once a day, when the program starts
    "lastUpdateCheck": "",      # the day of that look (2026-12-14)
}


def programDir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def bundledDataDir():
    """The text data that comes with the program (textdata next to the program, or inside the build)."""
    for base in (programDir(), Path(getattr(sys, "_MEIPASS", programDir()))):
        if (base / "textdata").is_dir():
            return base / "textdata"
    return programDir() / "textdata"


def _writable(folder):
    try:
        folder.mkdir(parents=True, exist_ok=True)
        probe = folder / ".write-test"
        probe.write_text("x", encoding="utf-8")
        probe.unlink()
        return True
    except OSError:
        return False


def chooseDataDir(override=None):
    if override:
        return Path(override)
    portable = programDir() / "data"
    if _writable(portable):
        return portable
    return Path(os.environ.get("APPDATA") or Path.home()) / "AshtadhyayiExplorer"


class JsonFile(dict):
    """A dict kept in a JSON file, saved safely (write to a temporary file, then replace)."""

    def __init__(self, path, defaults=None):
        super().__init__(defaults or {})
        self.path = Path(path)
        self._lock = threading.Lock()
        try:
            stored = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(stored, dict):
                self.update(stored)
        except (OSError, ValueError):
            pass

    def save(self):
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.path.with_suffix(".tmp")
            temp.write_text(json.dumps(self, ensure_ascii=False, indent=1), encoding="utf-8")
            temp.replace(self.path)


class Settings(JsonFile):
    def __init__(self, folder):
        super().__init__(Path(folder) / "settings.json", DEFAULTS)

    def option(self, key):
        return self.get(key, DEFAULTS.get(key))

    def set(self, key, value):
        self[key] = value
        self.save()


class UserData(JsonFile):
    """Bookmarks and study notes, keyed by the place in the program (a path such as sutraani/1/1/1)."""

    def __init__(self, folder):
        super().__init__(Path(folder) / "userdata.json", {"bookmarks": [], "notes": {}})
        if not isinstance(self.get("bookmarks"), list):
            self["bookmarks"] = []
        if not isinstance(self.get("notes"), dict):
            self["notes"] = {}

    # bookmarks: [{"path", "title", "added"}]
    def bookmarks(self):
        return list(self["bookmarks"])

    def isBookmarked(self, path):
        return any(b.get("path") == path for b in self["bookmarks"])

    def addBookmark(self, path, title):
        if self.isBookmarked(path):
            return False
        self["bookmarks"].append({"path": path, "title": title, "added": _now()})
        self.save()
        return True

    def removeBookmark(self, path):
        before = len(self["bookmarks"])
        self["bookmarks"] = [b for b in self["bookmarks"] if b.get("path") != path]
        self.save()
        return len(self["bookmarks"]) != before

    # notes: {path: {"title", "text", "changed"}}
    def note(self, path):
        entry = self["notes"].get(path)
        return entry.get("text", "") if isinstance(entry, dict) else ""

    def setNote(self, path, title, text):
        text = (text or "").strip()
        if text:
            self["notes"][path] = {"title": title, "text": text, "changed": _now()}
        else:
            self["notes"].pop(path, None)
        self.save()

    def notes(self):
        return [dict(entry, path=path) for path, entry in self["notes"].items() if isinstance(entry, dict)]


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def init(dataFolder=None, bundledFolder=None):
    global dataDir, settings, userdata, store
    dataDir = chooseDataDir(dataFolder)
    dataDir.mkdir(parents=True, exist_ok=True)
    settings = Settings(dataDir)
    userdata = UserData(dataDir)
    store = datastore.Store(bundledFolder or bundledDataDir(), dataDir / "textdata")


def show(text):
    """Text from the data in the script the person chose."""
    from .translit import convert
    return convert(text, settings.option("script"), settings.option("westernDigits")) if settings else text


def num(number):
    """A number written by the program (1.1.1) in the chosen digits."""
    from .translit import digits
    if not settings:
        return str(number)
    return digits(number, settings.option("script"), settings.option("westernDigits"))
