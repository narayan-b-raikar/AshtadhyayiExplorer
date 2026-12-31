# Ashtadhyayi Explorer: the zip of the portable copy, from the built program in dist\AshtadhyayiExplorer.
#     python tools/make_portable.py
# License: GNU General Public License v3 (GPL-3.0)
import sys
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from ashx import FOLDER, VERSION  # noqa: E402


def main():
    program = BASE / "dist" / FOLDER
    if not (program / f"{FOLDER}.exe").is_file():
        sys.exit(f"{program} is not there: build the program first (build_exe.bat).")
    target = BASE / "dist" / f"{FOLDER}-{VERSION}-portable.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as book:
        book.write(BASE / "installer" / "portable.txt", f"{FOLDER}/portable.txt")
        for path in sorted(program.rglob("*")):
            name = path.relative_to(program).as_posix()
            if path.is_file() and not name.startswith("data/"):      # never the data of the one who builds it
                book.write(path, f"{FOLDER}/{name}")
    print(f"{target}: {target.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
