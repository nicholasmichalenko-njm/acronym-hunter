"""4.335.0 offscreen (TS-4 of claude/stationkeeper-template-sets-direction.md): the Word template line over a set's three
pages (Not made yet, Up to date, The set changed since this was made), Make and Make Again, the files, Other Templates;
a new set from a Word template; and the menu's Global heading over Template Sets and Words and Terms (his cards of
2026-12-23). Fictional (Kestrel)."""
import os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt", SK_THEME="light")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortset as ES, globalsets as GSS, settemplate as ST, setvalues as SV, templatelib as TL
from PySide6.QtWidgets import QApplication
from skqt import design as theme, mainwin as MW, setplace as SP

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
reg = E.Registry(os.path.join(cfg, "efforts.json"))
d = os.path.join(tmp, "Kestrel"); os.makedirs(d); p = os.path.join(d, "Kestrel_Effort_List.xlsx")
L = E.EffortList(p, "Kestrel"); L.pending = True; L.save(); reg.put("Kestrel", path=p)
TL.Library(cfg).add("style", "Kestrel Body", {"type": "paragraph", "font": "Georgia", "size": 12.0}, summary="Georgia, 12 pt")
GSS.ensure(cfg); GSS.start(cfg, p, "efforts")
app = QApplication([]); theme.apply(app)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
vis = lambda b: b.isVisibleTo(w)
pump = lambda: [app.processEvents() for _ in range(4)]
w.templates_page.folder = lambda: os.path.join(tmp, "Output", "Templates")
line = w.std_bar.tpl

check("the menu: Global, over Template Sets and Words and Terms", dict(MW.RAIL).get("Global") == [("tplsets", "Template Sets"), ("refs", "Words and Terms")])
w.open_effort("Kestrel"); pump(); w.rail_go("prodstd"); pump()
check("over the effort's Formatting: its Word template, not made yet", vis(line) and line.name.text() == "Kestrel's Word Template" and line.said.text() == "Not made yet"
      and vis(line.b_make) and line.b_make.text() == "Make the Template" and line.files.text() == "", (line.name.text(), line.said.text(), line.b_make.text()))
made = line.make(); pump()
check("Make: a file in the effort's folder, by the effort's name", made and len(made) == 1 and os.path.isfile(made[0]) and made[0].startswith(d) and os.path.basename(made[0]).startswith("Kestrel v1"), made)
check("... Up to date, Make Again, and the file to open", line.said.text() == "Up to date" and line.b_make.text() == "Make Again" and os.path.basename(made[0]) in line.files.text() and line.open(0) == made[0])
w.effortfmt_page.table.put("body_size", 13.0); pump(); line.look()
check("a value changed: the line says so", line.said.text() == "The set changed since this was made", line.said.text())
for k in ("styles", "designs"):
    w.rail_go(k); pump()
    check(f"the same line over {k}", vis(line) and line.said.text() == "The set changed since this was made")
w.go("formatstd"); pump(); check("not over Page Layout, a part of Formatting", not vis(line) and not line.watch.isActive())
w.rail_go("rules"); pump(); check("... nor Rules", not vis(line))
w.go("home"); pump(); check("... nor a page of the effort's work", not vis(line) and not line.watch.isActive())

SP.open_set(w, "limited"); pump()
check("a Global set has one of its own", vis(line) and line.name.text() == "Word Template" and line.said.text() == "Not made yet" and line.b_make.text() == "Make the Template")
g = line.make(); pump()
check("... in the output folder, by the set's name", g and os.path.dirname(g[0]) == os.path.join(tmp, "Output", "Templates", "Global Sets") and os.path.basename(g[0]).startswith("Page-Limited Efforts v1"), g)
acts = [a.text() for a in line.b_more.menu().actions()]
check("More: the folder, and the lists the menu had", acts == ["Open the Folder", "Other Templates"] and line.open_folder() == os.path.dirname(g[0]), acts)
line.b_more.menu().actions()[1].trigger(); pump()
check("... Other Templates opens them, on this set", w.stack.currentWidget() is w.pages["templates"] and ES.set_here() == "limited")
os.remove(g[0]); SP.open_set(w, "limited"); pump()
check("a file deleted since is said, not offered", line.said.text() == "The file was moved or deleted" and line.files.text() == "" and line.open(0) is None, line.said.text())
real, ST.make = ST.make, lambda *a, **k: (_ for _ in ()).throw(OSError("the disk is full"))
check("a template that cannot be made says why, and nothing is remembered", line.make() is None and line.said.text() == "The file was moved or deleted" and vis(line.b_make) and line.b_make.isEnabled(), line.said.text())
ST.make = real

# ------------------------------------------------------------------ a set from a Word template
word = os.path.join(tmp, "Harbor Look.dotx"); shutil.copyfile(made[0], word)
w.rail_go("tplsets"); pump(); tp = w.tplsets_page; tp.b_new.click(); pump()
f = tp.f_from
check("New Set can start from a Word template", [f.itemText(i) for i in range(f.count())][-1] == "A Word Template...")
f.setCurrentIndex(f.count() - 1); tp.pick_word(""); check("no file picked: back to the set it was on", f.currentData() == "efforts", f.currentText())
tp.pick_word(word)
check("a file picked: its name, on the form", f.currentText() == "Harbor Look.dotx" and tp.f_name.text() == "Harbor Look")
s = tp.create(); pump()
check("... the set is made and opened, with the file's styles", s and s["name"] == "Harbor Look" and w.page_title.text() == "Harbor Look"
      and "Kestrel Body" in {v["name"] for v in SV.held(cfg, s["id"], SV.STYLE).values()}, s)
w.rail_go("tplsets"); pump(); tp.b_new.click(); bad = os.path.join(tmp, "Broken.dotx"); open(bad, "w").write("x"); n = len(GSS.sets(cfg))
tp.f_name.setText("Broken"); tp.pick_word(bad)
check("a file Word could not open: said under the form, no set made", tp.create() is None and vis(tp.f_why) and "could not be read" in tp.f_why.text() and len(GSS.sets(cfg)) == n, tp.f_why.text())
w.close()
print(f"QT SETTEMPLATE 43350 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
