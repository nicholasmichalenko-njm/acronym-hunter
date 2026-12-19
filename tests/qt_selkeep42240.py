"""4.224.0 offscreen (fix). His words 2026-12-18 17:14 MT: "Right click menu for acronyms doest work. It appears but
doesn't allow clicking drop-down menu options". Cause: highlighting a found acronym on Decide's page redrew the page
(the find's card opened) and the highlight was lost, so the right-click menu came up with Add selected as a term, Not a
term here and Add to exclusion list greyed. Now the words stay highlighted after the redraw. Fictional content (the
Kestrel program)."""
import csv, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from docx import Document
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
from skqt import acrpageview as PV
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["Term", "Definition", "Category", "Action"])
    wr.writerow(["KGS", "Kestrel Ground Station", "Acronym", "Include"])
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel"); L0.pending = True; L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
doc = os.path.join(tmp, "Kestrel_selkeep.docx")
d = Document()
d.add_paragraph("The KGS team tests the KQZ panel and the KLMB link. The PNTR mast stands by the KGS hut.")
d.save(doc)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
ap.scan([doc])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
check("the scan found KQZ", "KQZ" in ap.session.results, sorted(ap.session.results))
tx = [x for x in QApplication.allWidgets() if isinstance(x, PV.PageText) and x.isVisible()]
check("Decide shows the page as text", len(tx) == 1, len(tx))
tx = tx[0]
pv = tx.parentWidget()
while pv is not None and not hasattr(pv, "text_selected"):
    pv = pv.parentWidget()


def wait(s=0.8):
    t = time.time()
    while time.time() - t < s:
        app.processEvents(); time.sleep(0.02)


def highlight(word):
    plain = tx.toPlainText()
    k = plain.find(word)
    c = tx.textCursor(); c.setPosition(k); c.setPosition(k + len(word), QTextCursor.KeepAnchor); tx.setTextCursor(c)
    wait()


def menu_state():
    m = tx.show_menu(tx.cursorRect().center(), run=False)
    out = {}
    for a in m.actions():
        out[a.text()] = a.isEnabled()
        if a.menu() is not None:
            for b in a.menu().actions():
                out[a.text() + " > " + b.text()] = b.isEnabled()
    return out


# ---- the fault: a found acronym highlighted, then a right-click
highlight("KQZ")
check("the find's card opens for the highlighted acronym", pv is not None and pv.sel and pv.bar is not None)
check("the acronym stays highlighted after the page is redrawn", tx.textCursor().selectedText() == "KQZ",
      repr(tx.textCursor().selectedText()))
st = menu_state()
check("Add selected as a term can be clicked", st.get("Add selected as a term") is True, st)
check("Not a term here opens", st.get("Not a term here") is True, st)
check("Not a term here > This place only can be clicked", st.get("Not a term here > This place only") is True, st)
check("Not a term here > This effort can be clicked", st.get("Not a term here > This effort") is True, st)
check("Add to exclusion list opens", st.get("Add to exclusion list") is True, st)
check("Add to exclusion list > Every effort can be clicked", st.get("Add to exclusion list > Every effort") is True, st)

# ---- the kept highlight does not open the card again and again
calls = []
was = type(pv).select
type(pv).select = lambda self, idx: (calls.append(1), was(self, idx))[1]
wait(1.0)
check("keeping the highlight does not open the card again", not calls, len(calls))
type(pv).select = was

# ---- words with no find in them still work as before
pv.close_bar(); wait(0.4)
highlight("panel")
check("words with no find stay highlighted", tx.textCursor().selectedText() == "panel", repr(tx.textCursor().selectedText()))
st = menu_state()
check("Add selected as a term is offered for words with no find", st.get("Add selected as a term") is True, st)
check("Add to exclusion list > Every effort for words with no find", st.get("Add to exclusion list > Every effort") is True, st)

# ---- a click on a find (no highlight) still opens its card
pv.close_bar(); wait(0.4)
c = tx.textCursor(); c.clearSelection(); tx.setTextCursor(c); wait(0.4)
i = next(i for i, x in enumerate(pv.items) if x["term"] == "KLMB")
pv.link(f"f:{i}"); wait(0.4)
check("a click on a find still opens its card", pv.sel == [i] and pv.bar is not None, pv.sel)

print(f"{sum(checks)}/{len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
