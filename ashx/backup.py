# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""One file with everything that is the owner's own: the notes, the bookmarks and the settings (File, Save a backup;
File, Bring back a backup). For another computer, or after a loss. The same way brings what is in another copy of the
program (File, Bring notes and settings from another copy)."""

import json
import tempfile
import zipfile
from pathlib import Path

from . import appstate
from .datastore import replaceFile

OWN = ("settings.json", "userdata.json")
MARK = "ashtadhyayi-explorer.json"


def save(target, folder=None):
    """Write the backup, of the data folder of this program or of another one. A backup that breaks off
    leaves an older file of the same name as it was."""
    target = Path(target)
    folder = Path(folder or appstate.dataDir)
    temp = target.with_name(target.name + ".tmp")
    try:
        with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as book:
            book.writestr(MARK, json.dumps({"program": "Ashtadhyayi Explorer", "format": 1}))
            for name in OWN:
                if (folder / name).is_file():
                    book.write(folder / name, name)
        with zipfile.ZipFile(temp) as book:
            if book.testzip():
                raise OSError(_("the file could not be written whole"))
        replaceFile(temp, target)
    finally:
        temp.unlink(missing_ok=True)


def restore(source):
    """Bring back a backup: its notes and bookmarks are added to those here, and its settings are used. What it
    changes is kept before in the folder backups. Returns (notes, bookmarks) that came."""
    try:
        with zipfile.ZipFile(source) as book:
            names = book.namelist()
            if MARK not in names or book.testzip():
                raise ValueError(_("it is not a backup of this program, or it is damaged"))
            stored = {name: json.loads(book.read(name).decode("utf-8")) for name in OWN if name in names}
            if not all(isinstance(value, dict) for value in stored.values()):
                raise ValueError(_("it is not a backup of this program, or it is damaged"))
            save(_before())
    except (zipfile.BadZipFile, UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError(_("it is not a backup of this program, or it is damaged")) from None
    own = appstate.userdata
    marks = notes = 0
    came = stored.get("userdata.json") or {}
    for mark in came.get("bookmarks") or []:
        if isinstance(mark, dict) and mark.get("path") and not own.isBookmarked(mark["path"]):
            own["bookmarks"].append(mark)
            marks += 1
    for path, note in (came.get("notes") or {}).items():
        if not isinstance(note, dict) or not note.get("text"):
            continue
        here = own["notes"].get(path)
        if here is None:
            own["notes"][path] = note
        elif note["text"] in here.get("text", ""):
            continue
        else:                                           # both are kept in one note
            own["notes"][path] = dict(here, text=here.get("text", "") + "\n\n" + note["text"])
        notes += 1
    own.save()
    for key, value in (stored.get("settings.json") or {}).items():
        if (key in appstate.DEFAULTS or key == "dictionariesOff") and key != "lastUpdateCheck":
            appstate.settings[key] = value
    appstate.settings.save()
    return notes, marks


def fromCopy(folder):
    """Bring what is in the data folder of another copy of the program, as restore() does. The other copy stays as it is."""
    with tempfile.TemporaryDirectory(dir=appstate.dataDir) as place:
        save(Path(place) / "copy.zip", folder)
        return restore(Path(place) / "copy.zip")


def _before():
    import datetime
    folder = appstate.dataDir / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"before-{datetime.datetime.now():%Y-%m-%d-%H%M%S}.zip"
