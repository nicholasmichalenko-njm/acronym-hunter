"""4.233.0 offscreen: VT1, variants of a decided term follow it (his card 2026-12-18 19:55 MT: "Yes, tie them
automatically"). SDS added to the effort list with its meaning: SDSs, SDS. and Sds found in the same effort are tied to it
and never come to decide; Untie is remembered; taken off the list, the ties made go. Invented terms, fictional file."""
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
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrselbar as SB, acrkeepbar as KB, acrmove as MV
import acrpages as AG
import acrfix as F
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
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


SOW = make("Kestrel_Variants_SOW.docx", [
    ("1. SCOPE", "The contractor shall install the SDS unit beside the rack. Two SDSs are spares; the SDS's case and the "
                 "SDSes stay. KGFs: one KGF."),
    ("2. DELIVERY", "Each Sds ships with one ZQPM cable and the KTVX-8 plan. See the S.D.S. guide.")])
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
from skqt import decidecard as DD, acrmargin as MG
from skqt import acrdecide


def labels(bar):
    return [b.text() for b in bar.findChildren(QPushButton) if b.isVisibleTo(bar) and b.text() != "Pin to the right"] if bar is not None else []


def show(part):
    key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if part in str(op.list.item(i).data(0x0100)))
    op.go(key); op.wait(); app.processEvents()
    return key


def pick(term, n=0):
    idx = [i for i, x in enumerate(op.items) if x.get("term") == term and op.visible(i) and not x.get("behind")]
    op.select(idx[n:n + 1]); app.processEvents()
    return op.bar


import acrpages as AG, acrvariants as VT
check("Word text folds the plurals into SDS when it reads (SDSs, SDS's, SDSes); S.D.S. is a find of its own",
      "SDS" in s.results and "S.D.S." in s.results and not any(t in s.results for t in ("SDSs", "SDS's", "SDSes")), sorted(s.results))
key = next(l for l in s.results["SDS"]["locations"])
for t in ("SDSs", "SDS.", "Sds"):                  # as a picture's reading gives them
    s.results[t] = {"status": "NEW CANDIDATE", "locations": [key], "count": 1, "category": "Acronym", "definitions": []}
found = ["SDS", "SDSs", "SDS.", "Sds", "S.D.S."]
check("before SDS is decided, its writings are to decide", all(AG.state_of(s.results[t]) == "decide" for t in found), found)
check("base_of: plural, final period, other capitals; not another term", VT.base_of("SDSs", {"SDS"}) == ("SDS", "plural")
      and VT.base_of("SDS.", {"SDS"}) == ("SDS", "form") and VT.base_of("Sds", {"SDS"}) == ("Sds" and "SDS", "form")
      and VT.base_of("SDSX", {"SDS"}) is None and VT.base_of("SDS", {"SDS"}) is None)
s.results["SDS"]["selected_definition"] = "Kestrel Signal Distribution System"
s.set_status(["SDS"], "In the list")
s.effort.rows["SDS"]["Definition"] = "Kestrel Signal Distribution System"
s.apply_effort()
others = [t for t in found if t != "SDS"]
check("SDS on the list: each other writing is tied to it, never to decide", all(AG.state_of(s.results[t]) == "tied"
      for t in others), {t: s.results[t].get("status") for t in others})
check("... with its meaning", all(s.results[t].get("selected_definition") == "Kestrel Signal Distribution System" for t in others),
      {t: s.results[t].get("selected_definition") for t in others})
check("... and none is a row of its own on the list", not any(t in s.effort.rows for t in others))
check("... the ties made are remembered with the session", set(s.variants_auto) == set(others), s.variants_auto)
t1 = others[0]
(s.clear_plural if t1 in s.plurals else s.clear_form)(t1)
check("Untie one: it is to decide again, and not tied again by itself", AG.state_of(s.results[t1]) == "decide"
      and t1 in s.variant_no and t1 not in s.variants_auto, (s.results[t1].get("status"), s.variant_no))
s.save()
s2 = type(s)(s.ws) if False else s
s.effort.set_status(["SDS"], "Not a term"); s.apply_effort()
check("SDS taken off the list (Not a term): the ties made go", not s.variants_auto and all(not s.results[t].get("plural_of")
      and not s.results[t].get("form_of") for t in others), s.variants_auto)
import acrvariants as VV
check("other capitals: never a deliberate mixed form or an English word (PoP is not POP, Its is not ITS)",
      VV.base_of("PoP", {"POP"}) is None and VV.base_of("Its", {"ITS"}) is None and VV.base_of("Kqz", {"KQZ"}) == ("KQZ", "form"),
      (VV.base_of("PoP", {"POP"}), VV.base_of("Its", {"ITS"}), VV.base_of("Kqz", {"KQZ"})))
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
