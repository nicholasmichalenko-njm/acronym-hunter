"""4.256.0 (SR2 of claude/stationkeeper-scif-ready-direction.md, open item 118; open item 206, the small batch): in
SCIF-ready, a Production Datum (Global Standards) folder that OneDrive or another sync tool uploads gets the team
folder's SCIF-ready warning when it is connected and wherever the connection is shown. A warning, never a refusal; out of
SCIF-ready nothing is said (a synced folder is how a team shares the Datum)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
import app_gui as A  # noqa: F401
import secure, workmode as WM
import globalfolder as GF
from skqt import globalview as GV

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


od = os.path.join(tmp, "OneDrive - Kestrel"); os.environ["OneDriveCommercial"] = od
synced = os.path.join(od, "Datum"); local = os.path.join(tmp, "Local", "Datum")
for p in (synced, local):
    os.makedirs(p)

secure.ACTIVE = False
check("out of SCIF-ready a synced Datum folder says nothing", WM.datum_warning({}, synced) == "")
secure.ACTIVE = True
w = WM.datum_warning({}, synced)
check("SCIF-ready: a synced Datum folder is warned of, in the team folder's words", w and w == WM.folder_warning({}, synced), w)
check("SCIF-ready: a local Datum folder says nothing", WM.datum_warning({}, local) == "")
check("SCIF-ready: no folder says nothing", WM.datum_warning({}, "") == "")
check("where the connection is shown, the warning follows the folder's line", w in GV.folder_words(os.path.join(tmp, "cfg"), synced),
      GV.folder_words(os.path.join(tmp, "cfg"), synced))
check("... and not for a local folder", "OneDrive" not in GV.folder_words(os.path.join(tmp, "cfg"), local))


class Host:
    config_dir = os.path.join(tmp, "cfg")
    said = []

    def status(self, t):
        self.said.append(t)


class Label:
    def __init__(self):
        self.t = ""

    def setText(self, t):
        self.t = t

    def text(self):
        return self.t


class Page:                       # the Settings card's parts that link() shows again
    host = Host()
    gsl_text, gsl_folder = Label(), Label()


got = GV.link(Page(), synced)
check("connecting is not refused: the folder is kept", got == synced and GF.folder() == synced)
check("... and the warning is said when it is connected", any(w == s for s in Host.said), Host.said)
check("... and the card's line holds it", w in Page.gsl_folder.text(), Page.gsl_folder.text())
Host.said.clear()
GV.link(Page(), local)
check("connecting a local folder says no warning", not any("OneDrive" in s for s in Host.said), Host.said)
secure.ACTIVE = False
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
