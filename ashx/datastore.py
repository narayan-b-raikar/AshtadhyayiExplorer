# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""The text data of ashtadhyayi.com (github.com/ashtadhyayi-com/data), kept on this computer.

Every file is stored gzip-compressed as <folder>/<path>.gz with a manifest.json that records the
GitHub blob id of each file. Two folders are read:
- the data that comes with the program (textdata next to the program), and
- downloaded updates (textdata in the user's data folder); a file there wins over the bundled one.
Only text is kept: audio, courses, video and program code of the website are left out.
"""

import gzip
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from collections import OrderedDict
from pathlib import Path

REPO = "ashtadhyayi-com/data"
BRANCH = "master"
TREE_URL = f"https://api.github.com/repos/{REPO}/git/trees/{BRANCH}?recursive=1"
RAW_URL = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/"
CDN_URL = f"https://cdn.jsdelivr.net/gh/{REPO}@{BRANCH}/"
USER_AGENT = "AshtadhyayiExplorer (desktop program)"
MANIFEST = "manifest.json"

_SKIP_FOLDERS = ("audio/", "courses/", ".github/", "dhatu/vidyut/")
# From dhatu/vidyut only the list of dhatus with their accents is kept: the step-by-step prakriya needs it.
_DHATUPATHA = re.compile(r"dhatu/vidyut/vidyut_dhatupatha_(\d+)\.tsv")


class DataError(OSError):
    """A data file is missing, cannot be read or cannot be downloaded."""


def replaceFile(temp, target):
    """Put a finished temporary file in the place of target. Windows refuses this for a moment while another program
    (a virus scanner, a backup) has the file open: it is tried again for about two seconds."""
    for turn in range(12):
        try:
            os.replace(temp, target)
            return
        except PermissionError:
            if turn == 11:
                raise
            time.sleep(0.03 * (turn + 1))


def wanted(paths):
    """Which repository files are text data for this program.

    Dictionaries come twice: one combined file and the same text in chunks (name-0.json is the word
    index). The chunks are kept when there is a word index, otherwise the combined file."""
    paths = set(paths)
    result = []
    lists = sorted((int(m.group(1)), p) for p in paths for m in [_DHATUPATHA.fullmatch(p)] if m)
    if lists:
        result.append(lists[-1][1])   # the newest list of dhatus with accents
    for path in sorted(paths):
        name = path.rsplit("/", 1)[-1]
        if path.startswith(_SKIP_FOLDERS) or "/" not in path or name.startswith("."):
            continue
        if not name.endswith((".txt", ".json")) or "deprecated" in name:
            continue
        if path.startswith("kosha/"):
            match = re.fullmatch(r"(.+)-(\d+)\.json", name)
            if match:
                if f"kosha/{match.group(1)}-0.json" not in paths:
                    continue          # chunks without a word index: the combined file is used
            elif f"kosha/{name[:-5]}-0.json" in paths:
                continue              # combined file whose chunks are used
        result.append(path)
    return result


def _request(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(req, timeout=timeout)


def remoteFiles():
    """{path: (blob id, size)} of the text files in the repository now (one GitHub request)."""
    try:
        with _request(TREE_URL) as answer:
            tree = json.loads(answer.read().decode("utf-8"))
    except OSError as error:
        raise DataError(_("Could not reach GitHub: {err}").format(err=error)) from error
    except ValueError as error:
        raise DataError(_("GitHub sent an answer that could not be read.")) from error
    blobs = {item["path"]: (item["sha"], item.get("size", 0)) for item in tree.get("tree", [])
             if item.get("type") == "blob"}
    return {path: blobs[path] for path in wanted(blobs) if blobs[path][1] > 0}


def download(path, progress=None):
    """The bytes of one repository file. progress(done, total) is called while it arrives."""
    quoted = urllib.parse.quote(path)
    errors = []
    for base in (RAW_URL, CDN_URL):
        try:
            with _request(base + quoted, timeout=120) as answer:
                total = int(answer.headers.get("Content-Length") or 0)
                parts, done = [], 0
                while True:
                    block = answer.read(256 * 1024)
                    if not block:
                        break
                    parts.append(block)
                    done += len(block)
                    if progress:
                        progress(done, total)
                return b"".join(parts)
        except OSError as error:
            errors.append(str(error))
    raise DataError(_("Could not download {path}: {err}").format(path=path, err="; ".join(errors)))


class Folder:
    """One folder of compressed data files with its manifest."""

    def __init__(self, root):
        self.root = Path(root)
        self.files = {}
        try:
            stored = json.loads((self.root / MANIFEST).read_text(encoding="utf-8"))
            self.files = {path: tuple(value) for path, value in stored.get("files", {}).items()}
        except (OSError, ValueError, AttributeError):
            self.files = {}

    def filePath(self, path):
        return self.root / (path + ".gz")

    def has(self, path):
        return path in self.files and self.filePath(path).is_file()

    def read(self, path):
        with gzip.open(self.filePath(path), "rb") as stream:
            return stream.read()

    def write(self, path, data, blob, size):
        target = self.filePath(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_suffix(".tmp")
        with gzip.open(temp, "wb", compresslevel=9) as stream:
            stream.write(data)
        replaceFile(temp, target)
        self.files[path] = (blob, size)

    def saveManifest(self):
        self.root.mkdir(parents=True, exist_ok=True)
        temp = self.root / (MANIFEST + ".tmp")
        temp.write_text(json.dumps({"repo": REPO, "files": self.files}, ensure_ascii=False, indent=0),
                        encoding="utf-8")
        replaceFile(temp, self.root / MANIFEST)


def parseJson(raw, path=""):
    """JSON of a data file. A few files have small mistakes (a missing comma between two fields);
    those are repaired so the text can still be shown."""
    text = raw.decode("utf-8-sig", errors="replace").strip()
    try:
        return json.loads(text)
    except ValueError:
        pass
    fixed = re.sub(r'"(\s*\n\s*)"', r'",\1"', text)             # "a": "x"\n "b": ...
    fixed = re.sub(r'([}\]])(\s*\n\s*)([{"])', r'\1,\2\3', fixed)  # }\n { between list items
    fixed = re.sub(r",(\s*[}\]])", r"\1", fixed)                    # trailing commas
    try:
        return json.loads(fixed)
    except ValueError as error:
        raise DataError(_("The data file {path} could not be read: {err}").format(path=path, err=error)) from error


class Store:
    """The data the program reads: updates first, then the data that came with the program."""

    def __init__(self, bundledRoot, updatesRoot, cacheSize=10):
        self.bundled = Folder(bundledRoot)
        self.updates = Folder(updatesRoot)
        self._cache = OrderedDict()
        self._cacheSize = cacheSize
        self._lock = threading.RLock()

    def _folderFor(self, path):
        if self.updates.has(path):
            return self.updates
        if self.bundled.has(path):
            return self.bundled
        return None

    def has(self, path):
        return self._folderFor(path) is not None

    def paths(self):
        return sorted(set(self.bundled.files) | set(self.updates.files))

    def blob(self, path):
        folder = self._folderFor(path)
        return folder.files.get(path, ("", 0))[0] if folder else ""

    def size(self, path):
        folder = self._folderFor(path)
        return folder.files.get(path, ("", 0))[1] if folder else 0

    def raw(self, path):
        """The bytes of a data file that is not JSON (the list of dhatus with accents)."""
        folder = self._folderFor(path)
        if folder is None:
            raise DataError(_("The data file {path} is not on this computer. Use File, Update the data.")
                            .format(path=path))
        try:
            return folder.read(path)
        except OSError as error:
            raise DataError(_("The data file {path} could not be read: {err}").format(path=path, err=error)) from error

    def loadUncached(self, path):
        """The parsed JSON of a data file, read without keeping it (for reading a large file once)."""
        folder = self._folderFor(path)
        if folder is None:
            raise DataError(_("The data file {path} is not on this computer. Use File, Update the data.")
                            .format(path=path))
        try:
            return parseJson(folder.read(path), path)
        except OSError as error:
            raise DataError(_("The data file {path} could not be read: {err}").format(path=path, err=error)) from error

    def load(self, path):
        """The parsed JSON of a data file (kept in memory for the files used most recently)."""
        with self._lock:
            if path in self._cache:
                self._cache.move_to_end(path)
                return self._cache[path]
        folder = self._folderFor(path)
        if folder is None:
            raise DataError(_("The data file {path} is not on this computer. Use File, Update the data.")
                            .format(path=path))
        try:
            value = parseJson(folder.read(path), path)
        except OSError as error:
            raise DataError(_("The data file {path} could not be read: {err}").format(path=path, err=error)) from error
        with self._lock:
            self._cache[path] = value
            while len(self._cache) > self._cacheSize:
                self._cache.popitem(last=False)
        return value

    def tryLoad(self, path, default=None):
        try:
            return self.load(path)
        except DataError:
            return default

    def forget(self):
        with self._lock:
            self._cache.clear()

    # ----- updates -----

    def changes(self, remote):
        """The repository files that are new or changed compared with this computer: [(path, blob, size)]."""
        result = []
        for path, (blob, size) in sorted(remote.items()):
            if self.blob(path) != blob:
                result.append((path, blob, size))
        return result

    def applyUpdates(self, changes, progress=None, cancelled=None):
        """Download the changed files into the updates folder. progress(index, count, path, done, total).
        Returns the number of files downloaded. Stops early when cancelled() is true."""
        count = 0
        try:
            for index, (path, blob, size) in enumerate(changes):
                if cancelled and cancelled():
                    break
                data = download(path, (lambda done, total, i=index, p=path:
                                       progress(i, len(changes), p, done, total or size)) if progress else None)
                self.updates.write(path, data, blob, size)
                count += 1
                if count % 10 == 0:
                    self.updates.saveManifest()
        finally:
            if count:
                self.updates.saveManifest()
                self.forget()
        return count
