# The built portable copy and the installer, as a person uses them (Windows only; it changes this account's APPDATA, so it
# runs only in the GitHub build).
#     python tests/check_portable_build.py ZIP SETUP [TEXTS [ZIP OF THE OTHER PROGRAM]]
# TEXTS: a folder with the downloaded texts, for a program whose zip has none.
# This file is the same in Ashtadhyayi Explorer and Tarkakosha Explorer.
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import winreg
import zipfile
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
package = __import__(next(p.parent.name for p in ROOT.glob("*/portable.py")))
FOLDER, NAME = package.FOLDER, package.NAME
if not os.environ.get("GITHUB_ACTIONS"):
    sys.exit("This check runs in the GitHub build only: it writes into APPDATA and the registry of the account.")

ZIP, SETUP = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
TEXTS = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 and sys.argv[3] else None
OTHER = Path(sys.argv[4]).resolve() if len(sys.argv) > 4 else None
WORK = Path("C:/portable check")
ROAMING = Path(os.environ["APPDATA"]) / FOLDER
NOTE = "ಇದು ನನ್ನ ಟಿಪ್ಪಣಿ"
user32, kernel32 = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
kernel32.OpenProcess.restype = kernel32.CreateFileW.restype = wintypes.HANDLE
failures = []


def check(condition, what):
    print(("ok   " if condition else "FAIL ") + what, flush=True)
    if not condition:
        failures.append(what)


# ----- windows and processes -----

def image(pid):
    handle = kernel32.OpenProcess(0x1000, False, pid)
    if not handle:
        return ""
    path, size = ctypes.create_unicode_buffer(32768), wintypes.DWORD(32768)
    kernel32.QueryFullProcessImageNameW(wintypes.HANDLE(handle), 0, path, ctypes.byref(size))
    kernel32.CloseHandle(wintypes.HANDLE(handle))
    return path.value


def textOf(window):
    text = ctypes.create_unicode_buffer(20000)
    user32.SendMessageTimeoutW(wintypes.HWND(window), 0x000D, 20000, text, 2, 1000, None)
    return text.value


described = {}


def describe(window, title):
    """What a dialog of Windows says that keeps its text in no window of its own: asked as a screen reader does."""
    if (window, title) not in described:
        script = ("Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes;"
                  "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
                  f"$d=[Windows.Automation.AutomationElement]::FromHandle([IntPtr]{window});"
                  "$d.FindAll('Descendants',[Windows.Automation.Condition]::TrueCondition)|%{$_.Current.Name}")
        try:
            said = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, timeout=40)
            text = said.stdout.decode("utf-8", "replace").strip()
        except subprocess.TimeoutExpired:
            text = ""
        if len(text) < 30:
            return text                     # it is only being made
        described[window, title] = text
    return described[window, title]


def press(window, button):
    """Press OK (1), Yes (6) or No (7) of a dialog, of either kind."""
    user32.PostMessageW(wintypes.HWND(window), 0x0466, button, 0)       # TDM_CLICK_BUTTON
    user32.PostMessageW(wintypes.HWND(window), 0x0111, button, 0)       # WM_COMMAND


def windows(folder):
    """[(window, class, title, text inside)] of the programs that run from folder."""
    found = []
    inside = os.path.normcase(str(folder)) + "\\"

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def look(window, _more):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(wintypes.HWND(window), ctypes.byref(pid))
        if user32.IsWindowVisible(wintypes.HWND(window)) and os.path.normcase(image(pid.value)).startswith(inside):
            kind = ctypes.create_unicode_buffer(200)
            user32.GetClassNameW(wintypes.HWND(window), kind, 200)
            texts = []

            @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
            def child(one, _more):
                texts.append(textOf(one))
                return True
            if kind.value == "#32770":
                user32.EnumChildWindows(wintypes.HWND(window), child, 0)
            found.append((window, kind.value, textOf(window), " ".join(texts)))
        return True
    user32.EnumWindows(look, 0)
    return [(window, kind, title, describe(window, title) if kind == "#32770" and len(text.strip()) < 30 else text)
            for window, kind, title, text in found]


def running(folder):
    """How many programs run from folder."""
    pids = (wintypes.DWORD * 4096)()
    size = wintypes.DWORD()
    ctypes.WinDLL("psapi").EnumProcesses(pids, ctypes.sizeof(pids), ctypes.byref(size))
    inside = os.path.normcase(str(folder)) + "\\"
    return sum(1 for pid in pids[:size.value // 4] if os.path.normcase(image(pid)).startswith(inside))


def until(condition, seconds=60):
    end = time.time() + seconds
    while time.time() < end:
        value = condition()
        if value:
            return value
        time.sleep(0.25)
    return None


def start(folder):
    subprocess.Popen([str(folder / f"{FOLDER}.exe")], cwd="C:\\")


def mainWindow(folder, name=NAME, seconds=60):
    return until(lambda: next((w for w in windows(folder) if w[1] != "#32770" and w[2].endswith(name)), None), seconds)


def dialog(folder, words, seconds=60):
    return until(lambda: next((w for w in windows(folder) if w[1] == "#32770" and words in w[3]), None), seconds)


def close(folder, name=NAME):
    window = mainWindow(folder, name, 5)
    if window:
        user32.PostMessageW(wintypes.HWND(window[0]), 0x0010, 0, 0)
    return until(lambda: not running(folder), 40) is not None


def session(folder, what, seconds=1.5):
    """Open, wait a moment, close."""
    start(folder)
    window = mainWindow(folder)
    check(window is not None, f"{what}: the window opens ({window and window[2] or windows(folder)})")
    time.sleep(seconds)
    check(close(folder), f"{what}: and closes")


# ----- what is written outside -----

class Watch(threading.Thread):
    """Every file that is made or changed in the profile of the account while it runs, also those deleted at once."""

    def __init__(self):
        super().__init__(daemon=True)
        self.seen, self.stopped = set(), False
        self.handle = kernel32.CreateFileW(os.environ["USERPROFILE"], 1, 7, None, 3, 0x02000000, None)
        self.start()
        time.sleep(0.5)

    def run(self):
        buffer, size = ctypes.create_string_buffer(65536 * 8), wintypes.DWORD()
        while not self.stopped:
            if not kernel32.ReadDirectoryChangesW(wintypes.HANDLE(self.handle), buffer, len(buffer), True, 0x1 | 0x2 | 0x10,
                                                  ctypes.byref(size), None, None):
                return
            at, raw = 0, buffer.raw
            while size.value:
                step = int.from_bytes(raw[at:at + 4], "little")
                length = int.from_bytes(raw[at + 8:at + 12], "little")
                self.seen.add(raw[at + 12:at + 12 + length].decode("utf-16-le", "replace"))
                if not step:
                    break
                at += step

    def stop(self):
        self.stopped = True
        (Path(os.environ["USERPROFILE"]) / "watch-end.txt").write_text("x")
        self.join(5)
        (Path(os.environ["USERPROFILE"]) / "watch-end.txt").unlink()
        return sorted(p for p in self.seen if "watch-end" not in p)


# Windows and the build machine write these for every program
NOISE = ("\\microsoft\\windows\\", "\\connecteddevicesplatform", "ntuser.dat", "\\microsoft\\clr_", "\\packages\\microsoft",
         "\\d3dscache", "\\crashdumps", "\\usrclass.dat", "\\.dotnet", "\\diagnostics\\", "\\microsoft\\internet explorer\\",
         "\\iconcache", "\\cryptneturlcache", "\\microsoft\\onedrive", "\\microsoft\\edge", "\\mozilla", "\\temp\\firefox",
         "\\microsoft\\powershell", "\\tokenbroker")


def ownFiles(paths):
    folders = {"appdata", "appdata\\local", "appdata\\roaming", "appdata\\local\\temp", "appdata\\local\\microsoft",
               "appdata\\locallow", "appdata\\local\\packages", "appdata\\roaming\\microsoft", "appdata\\local\\microsoft\\windows",
               "appdata\\roaming\\microsoft\\windows"}
    return [p for p in paths if p.lower() not in folders and not any(n in "\\" + p.lower() for n in NOISE)]


def registry():
    """The keys under HKEY_CURRENT_USER\\Software, two levels deep."""
    found = set()
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Software") as top:
        for number in range(winreg.QueryInfoKey(top)[0]):
            name = winreg.EnumKey(top, number)
            found.add(name)
            try:
                with winreg.OpenKey(top, name) as inner:
                    found.update(f"{name}\\{winreg.EnumKey(inner, i)}" for i in range(winreg.QueryInfoKey(inner)[0]))
            except OSError:
                pass
    return found


def shortcuts():
    places = [Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu", Path(os.environ["USERPROFILE"]) / "Desktop"]
    return [p for place in places if place.is_dir() for p in place.rglob("*.lnk") if NAME in str(p)]


# ----- files -----

def extract(book, place):
    place.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(book) as opened:
        opened.extractall(place)
        return place / opened.namelist()[0].split("/")[0]


def unpack(place):
    folder = extract(ZIP, place)
    if TEXTS:
        shutil.copytree(TEXTS, folder / "data" / "textdata", dirs_exist_ok=True)
    return folder


def prints(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha1(p.read_bytes()).hexdigest()
            for p in Path(folder).rglob("*") if p.is_file()}


def own(folder):
    """The files a person made, without the settings (the program writes its place into them when it closes)."""
    return {name: value for name, value in prints(folder).items()
            if name.split("/")[0] in ("userdata.json", "private", "private-removed") or name.startswith("textdata/")}


def write(folder, place="x/1", text=NOTE):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "userdata.json").write_text(json.dumps({
        "bookmarks": [{"path": place, "title": "ಚಿಹ್ನೆ", "added": ""}], "notes": {place: {"title": "t", "text": text}}},
        ensure_ascii=False), encoding="utf-8")


def note(folder, place="x/1"):
    try:
        return json.loads((folder / "userdata.json").read_text(encoding="utf-8"))["notes"][place]["text"]
    except (OSError, ValueError, KeyError):
        return None


def setup(*options):
    """The installer without its window; /D is the last word, without quotes."""
    code = subprocess.run(f'"{SETUP}" /S ' + " ".join(options), timeout=600).returncode
    check(code == 0, f"the installer ends well ({code})")


# ----- the checks -----

def twoFolders():
    one, two = unpack(WORK / "ನನ್ನ ಪುಸ್ತಕಗಳು 1"), unpack(WORK / "second folder")
    keys, watch = registry(), Watch()
    start(one)
    start(two)
    check(mainWindow(one) is not None and mainWindow(two) is not None, "two copies in two folders are open together")
    start(one)
    time.sleep(4)
    count = sum(1 for w in windows(one) if w[2].endswith(NAME))
    check(count == 1, f"a second start of the same copy opens no second window ({count})")
    indexes = [n for n in ("koshaindex.db", "verbindex.bin") if TEXTS]
    for name in indexes:
        check(until(lambda: (one / "data" / name).exists(), 400) is not None, f"{name} is made in the data folder")
    time.sleep(2)
    check(close(one) and close(two), "both close")
    for folder in (one, two):
        check((folder / "data" / "settings.json").exists() and
              (folder / "data" / "program.txt").read_text(encoding="utf-8").strip() == NAME, "each has its own data folder")
    write(one / "data")
    session(one, "the first folder again")
    check(note(one / "data") == NOTE and list((one / "data" / "backups").glob("userdata-*.json")), "the note is there, and a copy of it")
    check(note(two / "data") is None, "and not in the other copy")

    made = {name: (one / "data" / name).stat().st_mtime_ns for name in indexes}
    parent = WORK / "ಬೇರೆ ಕಡೆ" / "books & texts"
    parent.mkdir(parents=True)
    moved = Path(shutil.move(str(one), str(parent)))
    session(moved, "the folder moved to another place", 6)
    check(note(moved / "data") == NOTE and not one.exists(), "the note moved with it, and nothing is made at the old place")
    check(made == {name: (moved / "data" / name).stat().st_mtime_ns for name in indexes}, "the indexes are not made again")

    seen = watch.stop()
    left = ownFiles(seen)
    print(f"     {len(seen)} files changed in the profile of the account by all programs; not known as those of Windows:", left[:40])
    check(not left, "nothing is written outside the folders of the program")
    check(not registry() - keys or not [k for k in registry() - keys if FOLDER in k], f"nor in the registry {sorted(registry() - keys)[:10]}")
    check(not ROAMING.exists(), "nor in APPDATA")
    log = moved / "data" / "errors.log"
    entries = re.split(r"(?m)^(?=\[\d{4}-)", log.read_text(encoding="utf-8")) if log.exists() else []
    # the look for new texts can fail on a build machine: GitHub limits the questions from one address
    offline = [e for e in entries if "Could not reach GitHub" in e.split("\n", 1)[0]]
    if offline:
        print("     GitHub did not answer the look for new texts:", offline[0].split("\n", 1)[0])
    wrong = [e for e in entries if e.strip() and e not in offline]
    check(not wrong, f"no error of the program was written {wrong[:2]}")
    return moved, two


def update(folder):
    before = own(folder / "data")
    extract(ZIP, folder.parent)
    check(own(folder / "data") == before, "a new zip over the folder leaves the data as it is")
    keys = registry()
    setup("/PORTABLE", f"/D={folder}")
    check(own(folder / "data") == before and (folder / "portable.txt").exists(), "so does the installer")
    check(not (folder / "Uninstall.exe").exists() and not shortcuts() and
          not [k for k in registry() - keys if FOLDER in k], "for a portable copy it makes no shortcut and no key in the registry")
    session(folder, "after the update")
    check(note(folder / "data") == NOTE, "the note is still there")


def refused(folder):
    subprocess.run(["icacls", str(folder), "/deny", "*S-1-1-0:(OI)(CI)(WD,AD,WEA,WA)"], check=True, capture_output=True)
    before = prints(folder)
    try:
        start(folder)
        found = dialog(folder, "cannot write into its own folder")
        check(found is not None, f"a folder that cannot be written is told ({windows(folder)})")
        if found:
            print("    ", found[3][:300].replace("\n", " "))
            press(found[0], 1)
        check(until(lambda: not running(folder), 20) is not None, "and the program closes")
    finally:
        subprocess.run(["icacls", str(folder), "/remove:d", "*S-1-1-0"], check=True, capture_output=True)
    check(prints(folder) == before and not ROAMING.exists(), "nothing was changed, there or in APPDATA")

    inside = extract(ZIP, Path(os.environ["TEMP"]) / "Temp1_x.zip")
    start(inside)
    found = dialog(inside, "from inside the zip file")
    check(found is not None, f"a start from inside the zip is told ({windows(inside)})")
    if found:
        press(found[0], 1)
    until(lambda: not running(inside), 20)
    check(not (inside / "data").exists(), "and nothing is written there")
    shutil.rmtree(inside.parent, ignore_errors=True)


def firstStart():
    """The installed copy that was used before is found, and its things are copied."""
    write(ROAMING, "y/2", "ಹಳೆಯ ಟಿಪ್ಪಣಿ")
    (ROAMING / "settings.json").write_text('{"script": "kannada", "checkUpdatesAtStart": false}', encoding="utf-8")
    if TEXTS:
        shutil.copytree(TEXTS, ROAMING / "textdata")
    before = prints(ROAMING)
    new = extract(ZIP, WORK / "new")
    start(new)
    found = dialog(new, "starts for the first time")
    check(found is not None and "1 notes, 1 bookmarks" in found[3], f"it asks whether to copy ({found and found[3][:200]})")
    if found:
        press(found[0], 6)                                                      # Yes
    found = dialog(new, "Copied: your settings and", 120)
    check(found is not None, f"and says that it was copied ({windows(new)})")
    if found:
        press(found[0], 1)
    check(mainWindow(new) is not None, "then the window opens")
    time.sleep(1)
    check(close(new), "and closes")
    check(note(new / "data", "y/2") == "ಹಳೆಯ ಟಿಪ್ಪಣಿ" and
          json.loads((new / "data" / "settings.json").read_text(encoding="utf-8"))["script"] == "kannada", "the notes and settings came")
    check(prints(ROAMING) == before, "the old ones are as they were")
    shutil.rmtree(ROAMING)
    shutil.rmtree(new.parent, ignore_errors=True)


def installed():
    folder = WORK / "installed" / FOLDER
    setup(f"/D={folder}")
    check((folder / "Uninstall.exe").exists() and not (folder / "portable.txt").exists() and shortcuts(), "an ordinary installation")
    if TEXTS:
        shutil.copytree(TEXTS, folder / "data" / "textdata", dirs_exist_ok=True)
    write(folder / "data")
    session(folder, "the installed program")
    before = own(folder / "data")
    setup(f"/D={folder}")
    check(own(folder / "data") == before, "installing again leaves the data as it is")
    subprocess.run(f'"{folder / "Uninstall.exe"}" /S _?={folder}', timeout=300)
    check(note(folder / "data") == NOTE and not shortcuts(), "uninstalling without a question leaves the notes")


def together(folder):
    other = extract(OTHER, folder.parent)
    exe = next(other.glob("*Explorer.exe"))
    before = prints(folder)
    subprocess.Popen([str(exe)], cwd="C:\\")
    name = " ".join([exe.stem.removesuffix("Explorer"), "Explorer"])
    check(mainWindow(other, name) is not None, f"{name} opens beside it")
    start(folder)
    check(mainWindow(folder) is not None and mainWindow(other, name) is not None, "both programs are open together")
    time.sleep(3)
    box = next((w for w in windows(other) if w[1] == "#32770"), None)
    if box:
        press(box[0], 7)                                                        # No: it asks to download its texts
        time.sleep(1)
    check(close(folder) and close(other, name), "both close")
    after = prints(folder)
    changed = {n for n in set(before) | set(after) if before.get(n) != after.get(n)}
    check(all(n.startswith("data/") for n in changed) and note(folder / "data") == NOTE, f"only the data of {NAME} changed here {sorted(changed)[:8]}")
    owner = (other / "data" / "program.txt").read_text(encoding="utf-8").strip()
    check(owner == name and not (other / f"data-{FOLDER}").exists(), f"{name} has its own data folder")


def main():
    shutil.rmtree(WORK, ignore_errors=True)
    moved, two = twoFolders()
    update(moved)
    refused(two)
    if OTHER:
        together(moved)
    firstStart()
    installed()
    print(f"{len(failures)} failed: {failures}" if failures else "All passed.", flush=True)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
