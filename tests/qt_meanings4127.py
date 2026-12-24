"""4.127.0 offscreen: every meaning we know for a term shows as a suggestion (his words, 2026-12-06 07:46 MT: "sometimes
an acronym can have several meanings so all potential meanings should show as suggestions"). On Acronyms > The list a
term's other meanings (the customer's, a client list's, the Acronym Database, also for a term the scan did not see) are in
the Definition cell's tooltip and, for the selected term, in grey beside the list with Use this; a term with no
definition shows them in its cell, grey. A find's card lists every one, past the first four too. Nothing is added to
the database. Fictional content only."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DB_FILE = os.path.join(tmp, "db.csv")
with open(A.DB_FILE, "w", encoding="utf-8") as f:
    f.write("Term,Category,Definition,Action\nKDL,Acronym,Kestrel Data Link,Include\nKDL,Acronym,Kestrel Deep Lander,Include\n"
            "KWV,Acronym,Kestrel Wing Valve,Include\nKWV,Acronym,Kestrel Water Vent,Include\nKWV,Acronym,Kestrel Wire µV,Include\n"
            "KWV,Acronym,Kestrel Wire V,Include\n")
DB_BEFORE = open(A.DB_FILE, encoding="utf-8").read()
import effort as E, acrmore as AM, acrmeanings as MN
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
d0 = os.path.join(tmp, "Kestrel"); os.makedirs(d0)
L = E.EffortList(os.path.join(d0, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 980); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
__import__("listcard").as_finder_list(ap)   # 4.212.0 (AM3): the list card as the Acronym Finder shows it
ap.scan([os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Technical_Volume.docx")])
while ap.worker is not None and ap.worker.isRunning():
    app.processEvents()
app.processEvents()
s = ap.session
check("the effort's acronym session", s is not None)

# KDL: on the list as Kestrel Data Link; the customer says Kestrel Downlink; the database knows two meanings
AM.add_manual(s, "KDL", "Acronym", "Kestrel Data Link", "", ("results", "list"))
s.results["KDL"]["customer_definitions"] = ["Kestrel Downlink"]
# KWV: on the list with no definition; only the database knows it (three meanings), and the scan never saw it
AM.add_manual(s, "KWV", "Acronym", "", "", ("list",))
s.results.pop("KWV", None)
xs = MN.others(s, "KDL", "Kestrel Data Link")
check("KDL: every other meaning, the list's own left out, in the stated order",
      [(x["definition"], x["source"]) for x in xs] == [("Kestrel Downlink", "Customer"), ("Kestrel Deep Lander", "This PC")], xs)
check("KWV (not seen by the scan): all four database meanings, µV kept apart from V (review on PR 3)",
      [x["definition"] for x in MN.others(s, "KWV", "")] == ["Kestrel Wing Valve", "Kestrel Water Vent", "Kestrel Wire µV",
                                                             "Kestrel Wire V"],
      MN.others(s, "KWV", ""))

w.go("acrlist"); app.processEvents()
lp = w.acrlist_page
lp.f_status.setCurrentText("All statuses"); lp.fill(); app.processEvents()
row = {t: i for i, t in enumerate(lp.terms)}
check("both terms are on The list", "KDL" in row and "KWV" in row, lp.terms)
cell = lp.table.item(row["KDL"], 1)
check("KDL keeps its definition in the cell; its tooltip names the other meanings with their sources",
      cell.text() == "Kestrel Data Link" and "Kestrel Downlink (the customer's documents)" in cell.toolTip()
      and "Kestrel Deep Lander (the Acronym Database)" in cell.toolTip(), (cell.text(), cell.toolTip()))
cell = lp.table.item(row["KWV"], 1)
grey = D.color("faint").name()
check("KWV has no definition: its cell shows every suggestion, grey and in italics",
      cell.text() == "Suggested: Kestrel Wing Valve; Kestrel Water Vent; Kestrel Wire µV; Kestrel Wire V"
      and cell.foreground().color().name() == grey and cell.font().italic(), (cell.text(), cell.foreground().color().name()))
check("... and the list itself still holds no definition for it", not (lp.L.rows["KWV"].get("Definition") or "").strip())

lp.select(["KWV"]); app.processEvents()
ov = lp.others_view
check("selected: the other meanings show beside the list, each with Use this",
      ov is not None and not ov.isHidden() and ov.text().count("Use this") == 4 and "color:gray" in ov.text()
      and "none is taken or added to a database on its own" in ov.text(), ov.text() if ov else None)
ov.linkActivated.emit("1"); app.processEvents()
check("Use this makes it the list's definition", lp.L.rows["KWV"].get("Definition") == "Kestrel Water Vent", lp.L.rows["KWV"])
lp.select(["KWV"]); app.processEvents()
check("... after which the three others are still suggested", lp.others_view is not None
      and lp.others_view.text().count("Use this") == 3 and "Kestrel Water Vent" not in lp.others_view.text())
check("nothing was added to the Acronym Database", open(A.DB_FILE, encoding="utf-8").read() == DB_BEFORE)

# the card: seven meanings, all of them on the card (four keyed, the rest under other possibilities)
w.go("acronyms"); app.processEvents()
AM.add_manual(s, "KQM", "Acronym", "", "", ("results",))
s.results["KQM"].update(customer_definitions=["Kestrel Quad Mast", "Kestrel Quick Mount", "Kestrel Quiet Mode"],
                        client_definitions=["Kestrel Quality Manual", "Kestrel Queue Manager"],
                        in_db=True, definitions=["Kestrel Quantum Model", "Kestrel Quarter Mile"])
ap.f_status.setCurrentIndex(0); ap.fill(); app.processEvents()
ap.tabs.setCurrentIndex(1); app.processEvents()
ok = ap.select("KQM"); app.processEvents()
texts = " ".join(x.text() for x in ap.card_area.findChildren(QLabel))
want = ["Kestrel Quad Mast", "Kestrel Quick Mount", "Kestrel Quiet Mode", "Kestrel Quality Manual", "Kestrel Queue Manager",
        "Kestrel Quantum Model", "Kestrel Quarter Mile"]
check("the card lists all seven meanings, not only the first four", ok and all(x in texts for x in want),
      [x for x in want if x not in texts])
check("... a meaning past the first four says where it comes from", "Kestrel Quarter Mile   (the Acronym Database)" in texts
      or "Kestrel Queue Manager   (Customer's list)" in texts)
w.close()
n = sum(checks)
print(f"QT MEANINGS 4127 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
