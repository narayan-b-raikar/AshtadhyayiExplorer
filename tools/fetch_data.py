# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Download the text data of ashtadhyayi.com into the textdata folder of the source (for running from the source).

The built program and its installer do not contain this folder: they download the texts themselves
(ashx/getdata.py).

    python tools\\fetch_data.py                 all text data (about 200 MB compressed)
    python tools\\fetch_data.py sutraani dhatu  only these folders of the repository
    python tools\\fetch_data.py --list          show what would be downloaded, download nothing

Files that are already up to date are skipped, so the command can be run again after a break.
"""

import builtins
import sys
from pathlib import Path

builtins.__dict__.setdefault("_", lambda text: text)
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ashx import datastore  # noqa: E402


def main(args):
    listOnly = "--list" in args
    folders = [a.strip("/\\").replace("\\", "/") for a in args if not a.startswith("--")]
    folders = [a if a.endswith((".txt", ".json")) else a + "/" for a in folders]
    target = datastore.Folder(ROOT / "textdata")
    remote = datastore.remoteFiles()
    if folders:
        remote = {p: v for p, v in remote.items() if p.startswith(tuple(folders))}
    todo = [(p, b, s) for p, (b, s) in sorted(remote.items()) if target.files.get(p, ("",))[0] != b or not target.has(p)]
    total = sum(s for _p, _b, s in todo)
    print(f"{len(remote)} text files in the repository, {len(todo)} to download ({total / 1e6:.1f} MB).")
    if listOnly:
        for path, _blob, size in todo:
            print(f"  {path}  {size / 1e6:.2f} MB")
        return 0
    failed = 0
    for index, (path, blob, size) in enumerate(todo, start=1):
        print(f"[{index}/{len(todo)}] {path} ({size / 1e6:.1f} MB)", flush=True)
        try:
            data = datastore.download(path)
            datastore.parseJson(data, path)          # never ship a file the program cannot read
        except OSError as error:
            print(f"   FAILED: {error}")
            failed += 1
            continue
        target.write(path, data, blob, size)
        if index % 10 == 0:
            target.saveManifest()
    # files that left the repository are removed from this folder too
    for path in [p for p in target.files if p not in remote and not folders]:
        target.files.pop(path, None)
        target.filePath(path).unlink(missing_ok=True)
    target.saveManifest()
    print("Done." if not failed else f"Done, but {failed} file(s) failed. Run the command again.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
