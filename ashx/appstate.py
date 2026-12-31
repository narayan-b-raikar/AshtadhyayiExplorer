# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""State of the running program: folders, settings, bookmarks, study notes and the text data.

Settings, bookmarks, notes, downloaded texts and indexes are kept in the folder "data" next to the program (portable.py).
"""

import copy
import datetime
import json
import os
import sys
import threading
from pathlib import Path

from . import datastore
from .portable import choose as chooseDataDir, programDir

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
    "exportFormat": "docx",     # docx or pdf: what the last export made
    "exportNotes": True,        # the footnotes and other readings go into an export
    "exportTexts": [],          # the texts of the last export
    "exportParts": [],          # [[text, part]] that were ticked, for the next export
    "checkUpdatesAtStart": True,  # look for new texts of ashtadhyayi.com once a day, when the program starts
    "lastUpdateCheck": "",      # the day of that look (2026-12-14)
}


def bundledDataDir():
    """The text data that comes with the program (textdata next to the program, or inside the build)."""
    for base in (programDir(), Path(getattr(sys, "_MEIPASS", programDir()))):
        if (base / "textdata").is_dir():
            return base / "textdata"
    return programDir() / "textdata"


class JsonFile(dict):
    """A dict kept in a JSON file, saved safely (write to a temporary file, then replace)."""

    def __init__(self, path, defaults=None):
        super().__init__(copy.deepcopy(defaults or {}))
        self.path = Path(path)
        self.damaged = False
        self._lock = threading.Lock()
        try:
            stored = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(stored, dict):
                self.update(stored)
        except OSError:
            pass
        except ValueError:                  # damaged: a copy is kept, because the next save replaces the file
            self.damaged = True
            try:
                self.path.replace(self.path.with_suffix(".damaged.json"))
            except OSError:
                pass

    def save(self):
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.path.with_suffix(".tmp")
            with open(temp, "w", encoding="utf-8") as stream:
                stream.write(json.dumps(self, ensure_ascii=False, indent=1))
                stream.flush()
                os.fsync(stream.fileno())       # whole on the disk before it takes the place of the old one
            datastore.replaceFile(temp, self.path)


class Settings(JsonFile):
    def __init__(self, folder):
        super().__init__(Path(folder) / "settings.json", DEFAULTS)

    def option(self, key):
        """The value of a setting; one that is not of the right kind counts as never set."""
        usual = DEFAULTS.get(key)
        value = self.get(key, usual)
        return value if usual is None or isinstance(value, type(usual)) else usual

    def set(self, key, value):
        """Keep a setting. When the disk refuses it, the program goes on with it until it closes."""
        self[key] = value
        try:
            self.save()
        except OSError as error:
            from .common import logError
            logError(f"The settings could not be saved: {error}")


class UserData(JsonFile):
    """Bookmarks and study notes, keyed by the place in the program (a path such as sutraani/1/1/1)."""

    def __init__(self, folder):
        super().__init__(Path(folder) / "userdata.json", {"bookmarks": [], "notes": {}})
        self.kept = Path(folder) / "backups"
        if self.damaged:
            self._recover()
        if not isinstance(self.get("bookmarks"), list):
            self["bookmarks"] = []
        if not isinstance(self.get("notes"), dict):
            self["notes"] = {}

    # a copy of every day on which something changed
    COPIES = 15

    def keepCopy(self):
        """Once a day, at the start: a copy of the notes and bookmarks as they are now."""
        if not self["bookmarks"] and not self["notes"]:
            return
        now = json.dumps({"bookmarks": self["bookmarks"], "notes": self["notes"]}, ensure_ascii=False, indent=1)
        copies = self._copies()
        if copies and copies[-1].read_text(encoding="utf-8") == now:
            return
        self.kept.mkdir(parents=True, exist_ok=True)
        target = self.kept / f"userdata-{datetime.date.today().isoformat()}.json"
        temp = target.with_suffix(".tmp")
        temp.write_text(now, encoding="utf-8")
        datastore.replaceFile(temp, target)
        for old in self._copies()[:-self.COPIES]:
            old.unlink()

    def _copies(self):
        return sorted(self.kept.glob("userdata-*.json")) if self.kept.is_dir() else []

    def _recover(self):
        """The file was damaged: go on from the newest copy that can be read."""
        for copied in reversed(self._copies()):
            try:
                stored = json.loads(copied.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(stored, dict):
                self.update(stored)
                return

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
    try:
        userdata.keepCopy()
    except (OSError, UnicodeDecodeError):
        pass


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
