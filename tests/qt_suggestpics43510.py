"""4.351.0 offscreen (SM-B, open item 273): Suggest Meanings names a meaning written in a picture, and opens the picture there. His
words 2026-12-24 15:35 MT: "definitions already near the found acronyms or terms in the doc and images". Fictional content."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
import acrdoubt as DB
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
os.makedirs(A.DATA_DIR, exist_ok=True)
A.DB_FILE = os.path.join(A.DATA_DIR, "acronym_database.csv")
with open(A.DB_FILE, "w", encoding="utf-8-sig") as fh:
    fh.write("Term,Definition,Category,Action\nPDR,Preliminary Design Review,Acronym,Include\nKAX,Kestrel Air Exchange,Acronym,Include\n"
             "KQV,Kestrel Quick Vehicle,Acronym,Include\nKQV,Kestrel Quality Vault,Acronym,Include\n")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)


def make(name, heads):
    d = docx.Document()
    for h, text in heads:
        d.add_heading(h, 1); d.add_paragraph(text)
    p = os.path.join(tmp, name); d.save(p)
    return p


from PIL import Image
BOXES = [((20, 40, 173, 56), "Payload Interface", 0.95, "read"), ((300, 40, 417, 56), "Mission Relay", 0.95, "read"),
         ((69, 60, 123, 76), "Module", 0.95, "read"), ((331, 60, 385, 76), "Beacon", 0.95, "read")]
calls = []
A._ocr_detail = lambda data: (calls.append(1), ("\n".join(r[1] for r in BOXES), BOXES))[1]
A.scan_readings = lambda data: (calls.append(1), BOXES)[1]
PNG = os.path.join(tmp, "pic.png"); Image.new("RGB", (460, 120), "white").save(PNG)
SOW = os.path.join(tmp, "Kestrel_A_SOW.docx")
d_ = docx.Document(); d_.add_heading("1. SCOPE", 1); d_.add_paragraph("The PIM is moved. The MRB runs. The KXQ closes."); d_.add_picture(PNG); d_.save(SOW)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage


def scan(paths):
    ap.scan(paths)
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    ap.fill(); app.processEvents()
    return ap.session


s = scan([SOW])
from skqt import suggestmeanings as SG
n = len(calls)
d = SG.open_(ap, run=False)
t0 = time.time()
while d.reading and time.time() - t0 < 60:
    app.processEvents(); time.sleep(0.02)
d.show(); app.processEvents()
r = d.row("PIM")
check("a meaning in a picture is proposed, under Check Each One", r is not None and r["group"] == "check" and r["meanings"][0]["definition"] == "Payload Interface Module", r)
check("Accept All Strong does not take it", not d.b_all.isEnabled())
check("the pictures were not read again", len(calls) == n, (n, len(calls)))
d.pick("PIM"); d.fv.wait(); app.processEvents()
check("the row says it is in a picture", "in a picture" in d.html_of(r) and "Payload Interface Module" in d.html_of(r), d.html_of(r))
check("the Preview opens the picture with the whole label boxed", d.fv.state == "picture" and d.fv.finds == [(20, 40, 173, 76)], (d.fv.state, d.fv.finds))
for _ in range(10):
    app.processEvents(); time.sleep(0.02)
lab, box = d.fv.info, d.fv.stack
check("the picture leaves room for the lines under it", box.geometry().bottom() < lab.geometry().top() or not lab.isVisible(), (box.geometry(), lab.geometry()))
check("the place is said once", "In a picture: " not in d.html_of(r) and "in a picture" in d.html_of(r), d.html_of(r))
t = d.accept_one()
check("Accept adds it with that meaning", t == "PIM" and s.effort.rows["PIM"].get("Definition") == "Payload Interface Module", s.effort.rows.get("PIM"))
if os.environ.get("SK_SHOT"):
    d.pick("MRB"); d.fv.wait()
    for _ in range(10):
        app.processEvents(); time.sleep(0.02)
    d.grab().save(os.environ["SK_SHOT"])
d.close()
print(f"QT SUGGEST PICTURES 43510 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
