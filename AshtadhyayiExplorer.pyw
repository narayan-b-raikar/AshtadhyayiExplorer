# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Start the program.

    pythonw AshtadhyayiExplorer.pyw              settings and notes in the data folder next to the program (ashx/portable.py)
    pythonw AshtadhyayiExplorer.pyw --data DIR   settings and notes in DIR
    pythonw AshtadhyayiExplorer.pyw --get-data   only download the texts, then exit (the installer runs this)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ashx import NAME, appstate, i18n, portable  # noqa: E402


def _dataArgument(args):
    if "--data" in args:
        index = args.index("--data")
        if index + 1 < len(args):
            return args[index + 1]
    return None


def _logUncaught(kind, value, trace):
    try:
        import traceback
        from ashx.common import logError
        logError("Uncaught " + "".join(traceback.format_exception(kind, value, trace)))
    except Exception:
        pass
    sys.__excepthook__(kind, value, trace)


def main():
    i18n.install("en")
    chosen = _dataArgument(sys.argv[1:])
    folder = appstate.chooseDataDir(chosen)
    if "--get-data" in sys.argv[1:]:
        portable.keepCaches(folder)
        appstate.init(folder)
        sys.excepthook = _logUncaught
        from ashx import getdata
        getdata.runAlone()
        return
    import wx
    from ashx import firststart
    app = wx.App(False)
    app.SetAppName(NAME)
    app.checker, opened = firststart.alreadyOpen(folder)
    if opened or not chosen and not firststart.ready(folder):
        return
    appstate.init(folder)
    i18n.install(appstate.settings.option("language"))
    sys.excepthook = _logUncaught
    from ashx.mainwin import MainFrame
    MainFrame()
    app.MainLoop()


if __name__ == "__main__":
    main()
