"""4.356.0 (open items D55 and D66): on Decide, a find that is only in a draft's figures has its card, as any find has; the
page names each find under its figure. With the effort's folder away the page says so, and opens again by itself when the
folder is back. Offscreen, on the fictional Kestrel effort. Fictional content only."""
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

hangguard.arm("QT FIGURE FINDS 43560", 600)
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
s, op = ap.session, ap.onpage
AK.add(w.ws, TV, {"at": "2026-12-03T10:00:00", "file": f"{TV} draft 3.docx", "terms": {}, "figures": {}, "unread": [], "figure_info": {}},
       doc=ids[(TV, 3)][0], version=ids[(TV, 3)][1])
DV.send_unlisted(s, TV, {"findings": [{"term": "KNAV", "kind": "unlisted"}, {"term": "KTLI", "kind": "unlisted", "figure": True, "where": "In Figure 2"},
                                      {"term": "KEPS", "kind": "unlisted", "figure": True, "where": "In Figure 4"}]}, files[(TV, 3)])
ap.fill(); op.refresh() if hasattr(op, "refresh") else None; pump(30)
KEY = DV.FROM + ": " + TV
at = {t: s.results[t]["locations"] for t in ("KNAV", "KTLI", "KEPS")}
check("the two finds are known by the draft alone", at["KTLI"] == [KEY] and at["KNAV"] != [KEY], at)
MV_ = __import__("skqt.acrmove", fromlist=["x"])
MV_.go_then(op, KEY, stay=True); pump(30)
said = op.text.toPlainText()
check("the page names each find under its figure", op.state == "text" and "Figure 2" in said and "Figure 4" in said and "KTLI" in said and "KEPS" in said, (op.state, said))
first = op.items[op.sel[0]]["term"] if op.sel else ""
check("the first is picked and its card is open", first in ("KTLI", "KEPS") and op.bar is not None and op.bar.isVisible(), (first, op.bar))
other = {"KTLI": "KEPS", "KEPS": "KTLI"}.get(first)
i = next((i for i, x in enumerate(op.items) if x.get("term") == other), None)
check("a click on the other opens its card", i is not None and op.link(f"f:{i}") is not None and op.bar is not None and [op.items[k]["term"] for k in op.sel] == [other])
check("... and the pages are not called done while they are left", op.key == KEY and op.left_here() == 2, op.left_here())

# D66: the effort's folder away and back
MV_.go_then(op, at["KNAV"][0], stay=True); pump(30)
if op.state == "reading":
    op.wait(30)
state = op.state
check("the draft's page shows", state in ("text", "pages"), state)
import skqt.saveask as SVA
home = os.path.dirname(w.ws.root); away = home + " away"
p = files[(TV, 3)]
os.rename(home, away); os.rename(p, p + ".away")
SVA.tick(w); op.go(op.key); pump()
check("with the folder away, the page says the effort's folder is away", op.state == "missing" and "effort's folder" in op.empty.text(), (op.state, op.empty.text()))
os.rename(away, home); os.rename(p + ".away", p)
for _ in range(3):
    SVA.tick(w); pump(20)
if op.state == "reading":
    op.wait(30)
check("... and opens again by itself when it is back, its find picked", op.state == state and [op.items[k]["term"] for k in op.sel] == ["KNAV"], (op.state, op.sel))

print(f"QT FIGURE FINDS 43560 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
