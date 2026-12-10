# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Small helpers shared by the windows: background work, clipboard, browser, the error log."""

import threading

import ui
import wx


def logError(text, withTrace=False):
    """Append to errors.log in the data folder (Tools, Open the error log)."""
    try:
        import datetime
        import traceback
        from . import appstate
        if appstate.dataDir is None:
            return
        entry = f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {text}\n"
        if withTrace:
            entry += traceback.format_exc() + "\n"
        path = appstate.dataDir / "errors.log"
        if path.exists() and path.stat().st_size > 1_000_000:
            path.replace(path.with_suffix(".old.log"))
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(entry)
    except Exception:
        pass


def runAsync(window, work, done):
    """Run work() in a thread, then call done(result, error) on the UI thread (skipped if the window closed)."""
    def worker():
        try:
            result, error = work(), None
        except OSError as exc:
            result, error = None, str(exc)
            logError(f"{type(exc).__name__}: {exc}", withTrace=True)
        except Exception as exc:  # keep the program alive; show the problem
            result, error = None, _("Unexpected error: {err}").format(err=exc)
            logError(f"Unexpected {type(exc).__name__}: {exc}", withTrace=True)
        wx.CallAfter(_deliver, window, done, result, error)
    threading.Thread(target=worker, daemon=True).start()


def _deliver(window, done, result, error):
    try:
        if window and not window.IsBeingDeleted():
            done(result, error)
    except RuntimeError:
        pass  # the window closed while the work ran


def openInBrowser(url):
    if url:
        wx.LaunchDefaultBrowser(url)
    else:
        ui.message(_("This item has no page on the website."))


def copyToClipboard(text):
    if text and wx.TheClipboard.Open():
        try:
            wx.TheClipboard.SetData(wx.TextDataObject(text))
        finally:
            wx.TheClipboard.Close()
        return True
    return False


def copyAndSay(text):
    if copyToClipboard(text):
        ui.message(_("Copied."))
