# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""A fast index of the dictionaries used for look-up, kept on this computer (dataDir/koshaindex.db).

Looking a word up in the dictionary files means reading files of up to 40 MB each time. So the entries
are read once, in the background after the program starts, into an SQLite file: every word with its
entries, compressed. After that a look-up and the list of words that start like a word take a moment.
The index is made again when the dictionaries change (File, Check for data updates).
"""

import json
import sqlite3
import threading
import zlib

from . import appstate

INDEX_FILE = "koshaindex.db"
VERSION = 2

_lock = threading.Lock()
_ready = False
_building = None
_progress = [0, 0]


def _paths(name):
    """The files of one dictionary: the word index and text chunks, or the single file."""
    store = appstate.store
    return sorted(p for p in store.paths()
                  if p.startswith(f"kosha/{name}-") and p.endswith(".json") or p == f"kosha/{name}.json")


def _chosen():
    """The names of the dictionaries in the index: the ones chosen for look-up."""
    from .lookup import enabled
    return [name for name, *_rest in enabled()]


def _signature(names):
    store = appstate.store
    return json.dumps([VERSION] + [[name] + [[p, store.blob(p)] for p in _paths(name)] for name in names])


def _target():
    return appstate.dataDir / INDEX_FILE if appstate.dataDir else None


def _connect(path):
    connection = sqlite3.connect(str(path), check_same_thread=False)
    connection.execute("PRAGMA query_only = ON")
    return connection


def _stored(path):
    """The signature saved in an index file, or None."""
    try:
        connection = sqlite3.connect(str(path))
        try:
            row = connection.execute("SELECT value FROM meta WHERE key = 'signature'").fetchone()
        finally:
            connection.close()
        return row[0] if row else None
    except sqlite3.Error:
        return None


def _entries(name):
    """(word, [entry text, ...]) of one dictionary, read from its files."""
    from .lookup import VERSE_KOSHAS, _data, _entryText, verseEntries
    if name in VERSE_KOSHAS:                                  # Amarakosha and the others in verses
        yield from verseEntries(name).items()
        return
    words = _data(f"kosha/{name}-0.json")
    single = _data(f"kosha/{name}.json")
    if not isinstance(words, dict) and isinstance(single, dict) and isinstance(single.get("words"), dict):
        words, texts = single["words"], single.get("text") or {}
    elif isinstance(words, dict):
        texts = {}
        for path in _paths(name):
            if not path.endswith("-0.json"):
                chunk = appstate.store.loadUncached(path)
                chunk = chunk.get("data") if isinstance(chunk, dict) else None
                if isinstance(chunk, dict):
                    texts.update(chunk)
    else:                                                     # entries by word (Abhyankar, Kannada)
        for word, value in (single or {}).items():
            items = value if isinstance(value, list) else [value]
            yield word, [_entryText(v) for v in items]
        return
    for word, ids in words.items():
        found = [texts[i.strip()] for i in str(ids).split(",") if i.strip() in texts]
        if found:
            yield word, [_entryText(text) for text in found]


def _build(target, signature, names):
    temp = target.with_name(target.name + ".tmp")
    if temp.exists():
        temp.unlink()
    connection = sqlite3.connect(str(temp))
    try:
        connection.execute("PRAGMA temp_store = MEMORY")     # no files in the temporary folder of Windows
        connection.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
        connection.execute("CREATE TABLE entry (word TEXT, dict TEXT, body BLOB)")
        _progress[:] = [0, len(names)]
        for number, name in enumerate(names):
            _progress[0] = number
            rows = ((word, name, zlib.compress("\x1e".join(texts).encode("utf-8"), 6))
                    for word, texts in _entries(name) if isinstance(word, str) and word)
            connection.executemany("INSERT INTO entry VALUES (?, ?, ?)", rows)
            connection.commit()
            appstate.store.forget()                  # the parsed files are not needed again
        connection.execute("CREATE INDEX entry_word ON entry (word)")
        connection.execute("INSERT INTO meta VALUES ('signature', ?)", (signature,))
        connection.commit()
    finally:
        connection.close()
    temp.replace(target)
    _progress[0] = _progress[1]


def _make():
    global _ready, _connection, _names
    target = _target()
    if target is None:
        return
    names = _chosen()
    signature = _signature(names)
    if _stored(target) != signature:
        _close()
        _build(target, signature, names)
    with _lock:
        _connection = _connect(target)
        _names = set(names)
        _ready = True


_connection = None
_names = set()


def _close():
    global _connection, _ready
    with _lock:
        _ready = False
        if _connection is not None:
            _connection.close()
            _connection = None


def prepare():
    """Make the index in the background (at start and after a data update)."""
    global _building
    with _lock:
        if _ready or (_building is not None and _building.is_alive()):
            return
        _building = threading.Thread(target=_safeMake, name="dictionaries", daemon=True)
        _building.start()


def _safeMake():
    try:
        from . import verbforms
        building = verbforms._building           # one big index at a time keeps the memory low
        if building is not None and building.is_alive():
            building.join()
        _make()
    except Exception as error:                  # the index only makes look-up faster; it works without it
        from .common import logError
        logError(f"Dictionary index: {error}", withTrace=True)


def ready():
    return _ready


def progress():
    """From 0 to 1 while the index is being made; None otherwise."""
    done, total = _progress
    return done / total if total and not _ready else None


def forget():
    """After a data update, or when other dictionaries are chosen: the index is made again."""
    _close()
    from .lookup import forget as forgetVerses
    forgetVerses()


def find(name, word):
    """The entries of one dictionary for one word, or None when the index is not ready or does not have
    the dictionary."""
    with _lock:
        if not _ready or _connection is None or name not in _names:
            return None
        rows = _connection.execute("SELECT body FROM entry WHERE word = ? AND dict = ?", (word, name)).fetchall()
    entries = []
    for (body,) in rows:
        entries += zlib.decompress(body).decode("utf-8").split("\x1e")
    return entries


def startingWith(prefix, limit, names=None):
    """Head words that start with prefix (in the dictionaries names, or all in the index), or None when the
    index is not ready."""
    with _lock:
        if not _ready or _connection is None:
            return None
        if names is not None and not set(names) <= _names:
            return None
        query = "SELECT DISTINCT word FROM entry WHERE word >= ? AND word < ?"
        values = [prefix, prefix + "\U0010ffff"]
        if names is not None:
            query += f" AND dict IN ({','.join('?' * len(names))})"
            values += list(names)
        rows = _connection.execute(query + " ORDER BY word LIMIT ?", values + [limit]).fetchall()
    return [word for (word,) in rows]


def make():
    """Make the index now, waiting for it (used while installing, with its own progress window)."""
    _make()
