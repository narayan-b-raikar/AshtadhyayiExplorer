# Runs first in the built program (PyInstaller, --runtime-hook). License: GNU General Public License v3 (GPL-3.0)
# PyInstaller makes a folder for pywin32 in the temporary folder of Windows at every start. In a portable copy it is made
# in the data folder of the program; when that cannot be written the program says so itself a moment later.
import os
import sys
import tempfile


def _keepInside():
    folder = os.path.dirname(os.path.realpath(sys.executable))
    if not os.path.isfile(os.path.join(folder, "portable.txt")):
        return
    place = os.path.join(folder, "data", "cache")
    if any(os.environ.get(n) and folder.lower().startswith(os.path.realpath(os.environ[n]).lower()) for n in ("TEMP", "TMP")):
        return                              # opened from inside the zip: the program does not go on
    try:
        os.makedirs(place, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
        tempfile.tempdir = place
    except OSError:
        pass


_keepInside()
