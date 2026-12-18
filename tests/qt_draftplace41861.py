"""4.186.1 (fix; open items row 143, found at 4.180.0): on Decide, a term the draft reading sent back to decide ("From our
drafts: <volume>") shows its place in that volume's draft. It said "is not on this PC where it was scanned", because the
find is kept by the volume's name and not by its file; the place is now the file of the volume's newest reading, as
Changes shows it. A volume whose draft file is not on this PC still says so, in its own words. Offscreen, on the
fictional Kestrel effort. Fictional content only."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
import acrchecks as AK, acrmore as AM, draftvols as DV, effort as E
from PySide6.QtWidgets import QAbstractButton, QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

hangguard.arm("QT DRAFT PLACE 41861", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
d = os.path.join(tmp, "Kestrel"); os.makedirs(d)
L = E.EffortList(os.path.join(d, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)


import docx


def draft(path, paras):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    dd = docx.Document()
    for style, text in paras:
        dd.add_heading(text, 1) if style == "h" else dd.add_paragraph(text)
    dd.save(path)
    return path


w.open_effort("Kestrel"); pump()
TV, MV = "Technical Volume", "Management Volume"
TEXT = {
    (TV, 1): [("h", "1.1 Approach"), ("p", "The Kestrel Ground Segment (KGS) links both sites.")],
    (TV, 2): [("h", "1.1 Approach"), ("p", "The Kestrel Ground Segment (KGS) links both sites. The KGONE relay and the "
                                           "KSTAY bus are kept. The KMV plan follows.")],
    (TV, 3): [("h", "1.1 Approach"), ("p", "The Kestrel Ground Station (KGS) links both sites. KNAV and KNEX carry the "
                                           "load, with KTHREE in reserve."),
              ("h", "2.4 Schedule"), ("p", "The KMV plan follows.")],
    (MV, 1): [("h", "1.0 Team"), ("p", "The KSTAY bus is managed here.")],
}
lib = DV._library(w.ws)
ids, files = {}, {}
for vol, n in ((TV, 3), (MV, 1)):
    doc = None
    for i in range(1, n + 1):
        p = draft(os.path.join(tmp, "files", vol, f"{vol} draft {i}.docx"), TEXT[(vol, i)])
        doc, v = lib.add(p, [{"x": f"{vol} {i}"}], doc_id=doc["id"] if doc else None, doc_name=vol, who="test", category="ours",
                         when=f"2026-12-0{i}T09:00", save=False)
        ids[(vol, i)], files[(vol, i)] = (doc["id"], v["id"]), p
    doc["draft"], doc["volume"] = True, vol
lib.save()


def term(text=1, head="1.1 Approach", spelled=(), first=True):
    return {"text": text, "figures": [], "para": 3, "head": head, "spelled_first": first, "spelled_as": list(spelled)}


def keep(vol, i, at, terms):
    snap = {"at": at, "file": f"{vol} draft {i}.docx", "terms": terms, "figures": {}, "unread": [], "figure_info": {}}
    AK.add(w.ws, vol, snap, doc=ids[(vol, i)][0], version=ids[(vol, i)][1])


w.go("acronyms"); pump()
ap = w.acronym_page
__import__("listcard").as_finder_list(ap)   # 4.212.0 (AM3): the list card as the Acronym Finder shows it
s = ap.session
for t, m in (("KGS", "Kestrel Ground Segment"), ("KGONE", "Kestrel Gone Relay"), ("KSTAY", "Kestrel Stay Bus"),
             ("KMV", "Kestrel Mission Vehicle")):
    AM.add_manual(s, t, "Acronym", m, "", ("results", "list"))
keep(TV, 1, "2026-12-01T10:00:00", {"KGS": term()})
keep(TV, 2, "2026-12-02T10:00:00", {"KGS": term(), "KGONE": term(), "KSTAY": term(), "KMV": term()})
keep(TV, 3, "2026-12-03T10:00:00", {"KGS": term(spelled=("Kestrel Ground Station",)), "KMV": term(head="2.4 Schedule"),
                                    "KNAV": term(), "KNEX": term(), "KTHREE": term()})
keep(MV, 1, "2026-12-02T11:00:00", {"KSTAY": term(head="1.0 Team")})
DV.send_unlisted(s, TV, {"findings": [{"term": t, "kind": "unlisted"} for t in ("KNAV", "KNEX", "KTHREE")]})
ap.fill(); pump()
left0 = ap._counts["To decide"]


ap.select("KNAV"); pump(20)
wv = ap.where_view
txt = wv.text.toPlainText() if wv is not None and hasattr(wv, "text") and hasattr(wv.text, "toPlainText") else ""
check("a term from a draft has its place view on Decide", wv is not None)
check("its place is found in the volume's draft, not said to be missing", wv is not None and wv.state != "missing", getattr(wv, "state", None))
check("the passage shows the term in the draft's text", wv is not None and wv.state == "text" and "KNAV" in txt, (getattr(wv, "state", None), txt[:200]))
check("the page finds the volume's draft by the find's place", ap.path_of(DV.FROM + ": " + TV) == files[(TV, 3)], ap.path_of(DV.FROM + ": " + TV))
os.rename(files[(TV, 3)], files[(TV, 3)] + ".away")
check("a draft not on this PC: no path", ap.path_of(DV.FROM + ": " + TV) == "", ap.path_of(DV.FROM + ": " + TV))
wv.show_k(); said = wv.text.toPlainText()
check("... and Decide says the volume's draft is not on this PC", wv.state == "missing" and said.startswith(TV + "'s draft is not on this PC"), said)
os.rename(files[(TV, 3)] + ".away", files[(TV, 3)])
check("a scanned file is still found by its own name", ap.path_of("nothing here.pdf") == "")
from skqt.whereview import parse_loc
check("a volume named with brackets keeps its whole name", parse_loc(DV.FROM + ": Volume II (Management)")[0] == DV.FROM + ": Volume II (Management)")
check("a file's place is read as before", parse_loc("Section L (1).pdf (p.3)") == ("Section L (1).pdf", 3, None))

print(f"QT DRAFT PLACE 41861 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
