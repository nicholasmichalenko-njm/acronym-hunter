"""4.291.0 offscreen (PN-A, open item 229). His words 2026-12-21 19:08 MT: "I need terminology to describe the components
and screens of the app. For example. When deciding on an acronym, what is the movable window called? I want a naming
system for the components and things in the app"; his cards: "Decision Card", "Preview", "Choice Buttons", "Guide page,
same words in hovers". The Guide has Parts of the App; the Decision Card's parts and Decide's parts name themselves in
their Hover Text; messages say Decision Card; the glossary check retires the old words. Fictional content (Kestrel)."""
import os, sys, tempfile, time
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
from PySide6.QtWidgets import QApplication, QMessageBox, QLabel
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, guide as GD, partnames as PN
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
import hangguard
import importlib.util
_spec = importlib.util.spec_from_file_location("glossary", os.path.join(os.path.dirname(HERE), "tools", "glossary.py"))
G = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(G)

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# 1. the Guide
order = [t[0] for t in GD.TOPICS]
check("the Guide has Parts of the App, right after What Stationkeeper does", order[:2] == ["start", "parts"], order[:3])
t = GD.TOPIC["parts"]
check("... in Getting started", t[1] == "Getting started" and t[2] == "Parts of the App", t[:3])
html = GD.topic_html("parts")
for words in ("Decision Card", "Preview", "Choice Button", "Quick Bar", "Grip Strip", "Resize Corner", "Term List",
              "Acronyms &gt; Decide &gt; Decision Card &gt; Never a Term &gt; Misread", "Hover Text", "Pop-up", "Notice"):
    check(f"... it names {words}", words in html)
check("... text only (no picture)", "<img" not in html)
check("... the Decide table lists every part of the page's picture, in order", len(PN.DECIDE) == 30      # 4.318.0: the Big Four
      and [d[0] for d in PN.DECIDE].index("Big Four") == [d[0] for d in PN.DECIDE].index("Choice Rows") - 1
      and [d[0] for d in PN.DECIDE].index("Part Tabs") == [d[0] for d in PN.DECIDE].index("State Line") + 1
      and PN.DECIDE[16][0] == "Decision Card" and PN.DECIDE[13][0] == "Preview", len(PN.DECIDE))

# 2. the glossary retires the old words, and keeps the labels
rule = next((r for r in G.RULES if r[0] == "part-names"), None)
check("the glossary has the part-names rule", rule is not None)
if rule is not None:
    _k, _say, bad, ok = rule
    flag = lambda s: bool(bad.search(ok.sub("", s)))           # noqa: E731
    for s in ("Pick a meaning on the acronym card", "Drag the margin card", "the preview window jumps",
              "Add missed text works on the page view", "the card's tiles", "the tiles on the card"):
        check(f"... retires {s!r}", flag(s))
    for s in ("Page view", "Open the Decision Card", "the Preview", "Click a tile to open the tool"):
        check(f"... keeps {s!r}", not flag(s))
    left = [h for h in G.hits() if h[2] == "part-names"]
    check("... and no text the app shows uses them", not left, left[:5])

# 3. Decide: the parts name themselves in their Hover Text
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel"); L0.pending = True; L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
doc = os.path.join(tmp, "Kestrel_parts.docx")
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


def wait(s=0.8):
    t1 = time.time()
    while time.time() - t1 < s:
        app.processEvents(); time.sleep(0.02)


wait(1.0)
check("the Term List names itself", ap.table.horizontalHeader().toolTip() == PN.hover("Term List"),
      ap.table.horizontalHeader().toolTip())
check("the Filter Button names itself (4.292.0; it was the Show Chooser)", ap.b_filter.toolTip().startswith("Filter Button: "), ap.b_filter.toolTip())
check("... and still does after the list is filled again", (ap.fill(), ap.b_filter.toolTip().startswith("Filter Button: "))[1], ap.b_filter.toolTip())
op = ap.onpage
check("the Place Line names itself", op.where.toolTip() == PN.hover("Place Line"), op.where.toolTip())
keyed = [x for x in (op.legend_row.itemAt(i).widget() for i in range(op.legend_row.count())) if isinstance(x, QLabel)]
check("the Color Key names itself", keyed and all(PN.hover("Color Key") in x.toolTip() for x in keyed),
      [x.toolTip() for x in keyed][:3])
from skqt import acrdecidetab as DT
for r in range(ap.table.rowCount()):
    DT.go_row(ap, r); wait(0.6)
    if op.bar is not None and len(op.sel) == 1:            # a term found once: the Quick Bar shows under its find
        break
f = op.bar
check("a row of the Term List opens a Decision Card", f is not None)
if f is not None:
    check("the Grip Strip says Drag to move the Decision Card", f.grip.toolTip() == PN.GRIP, f.grip.toolTip())
    check("the Resize Corner says Drag to resize the Decision Card", f.sizer.toolTip() == PN.CORNER, f.sizer.toolTip())
    heads = [x for x in f.findChildren(QLabel) if x.objectName() == "tileHead"]
    check("each Choice Row's heading names itself", heads and all(x.toolTip() == PN.choice_row(x.text()) for x in heads),
          [(x.text(), x.toolTip()) for x in heads])
    from skqt import quickbar as QB
    from skqt import cardmin as CM
    CM.minimize(op); wait(0.2)                             # 4.296.0: the Quick Bar shows while the card is minimized
    QB.place(op); wait(0.2)                                # it shows under the Selected Find as the Decision Card is placed
    q = getattr(op, "quick", None)
    check("the Quick Bar names itself", q is not None and q.toolTip().startswith(PN.hover("Quick Bar")),
          q.toolTip() if q is not None else None)
    check("... its Edit the Find opens it on the Decision Card", q is not None and "Decision Card" in q.btns["edit"].toolTip())
print(f"{sum(checks)}/{len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
