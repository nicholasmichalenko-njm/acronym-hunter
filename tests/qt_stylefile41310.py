"""4.131.0 offscreen: Make a Word file with these styles (step FS5 of
claude/stationkeeper-formatting-styles-first-direction.md). A new .docx where the person says, one sample line per
style, each style built from its row on the Styles tab: for the set shown, its own row else the name's row (a name
only another set holds left out); with no set, every Approved style. Other Word settings and fonts not on the PC are
said plainly. Never written over another file. Invented style names; no customer file is read."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import prodrules as PRL
import stylefile as SF
import stylelib as SL
from PySide6.QtWidgets import QApplication, QMessageBox
said = []
QMessageBox.information = staticmethod(lambda *a, **k: said.append(a[2] if len(a) > 2 else ""))
from skqt import design as D, stylestockview as SV
from skqt.mainwin import MainWindow
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


C = {"style_defs": {"Plover Body": {"type": "paragraph", "font": "Arial", "size": 11, "after": 6},
                    "Plover Head": {"type": "paragraph", "font": "Arial", "size": 14, "bold": True, "based_on": "Plover Body",
                                    "keep_next": True},
                    "Plover Em": {"type": "character", "italic": True, "color": "C00000"},
                    "Plover Grid": {"type": "table"},
                    "Plover Old": {"type": "paragraph", "size": 9}},
     "book_meta": {"Styles": {"Plover Head": {"set": "Plover RFP"}, "Plover Em": {"other": "kern=16"},
                              "Plover Old": {"status": "Retired"},
                              "_sets": [{"name": "Plover Body", "set": "Plover PL", "status": "Approved",
                                         "props": {"type": "paragraph", "font": "Georgia", "size": 10}, "meta": {}}]}}}

# ---------------------------------------------------------------- which rows (no window)
names = lambda rows: [r[0] for r in rows]
check("every Approved style: the name rows, a Retired row left out", names(SF.rows_for(C)) ==
      ["Plover Body", "Plover Em", "Plover Grid", "Plover Head"], names(SF.rows_for(C)))
pl = {n: v for n, v, _o in SF.rows_for(C, "Plover PL")}
check("a set: its own row in place of the name's row", pl.get("Plover Body", {}).get("font") == "Georgia", pl)
check("... and a name only another set holds is left out", "Plover Head" not in pl, list(pl))
check("a set with no row of its own uses the name's rows", names(SF.rows_for(C, "Plover RFP")) ==
      ["Plover Body", "Plover Em", "Plover Grid", "Plover Head"])

# ---------------------------------------------------------------- the file
out = os.path.join(tmp, "out")
p, rep = SF.make(os.path.join(out, "Plover styles.docx"), C, "Plover RFP", installed_fonts=["Times New Roman"])
check("the file is written where asked", p == os.path.join(out, "Plover styles.docx") and os.path.isfile(p), p)
z = zipfile.ZipFile(p)
ct = z.read("[Content_Types].xml").decode()
check("it is a Word document, not a template", "document.main+xml" in ct and "template.main+xml" not in ct)
st = z.read("word/styles.xml").decode()
doc = z.read("word/document.xml").decode()
check("every style is in the file", all(f'w:val="{n}"' in st for n in ("Plover Body", "Plover Head", "Plover Em", "Plover Grid")))
check("built from the row: the follower is based on its base", 'w:styleId="PloverHead"' in st and
      st.split('w:styleId="PloverHead"')[1].split("</w:style>")[0].count('w:basedOn w:val="PloverBody"') == 1)
check("a character style is not based on Normal", 'w:basedOn w:val="Normal"' not in st.split('w:styleId="PloverEm"')[1].split("</w:style>")[0])
check("a sample line in each paragraph style", '<w:pStyle w:val="PloverBody"/>' in doc and '<w:pStyle w:val="PloverHead"/>' in doc)
check("a run in the character style, a small table in the table style", '<w:rStyle w:val="PloverEm"/>' in doc
      and '<w:tblStyle w:val="PloverGrid"/>' in doc)
check("the base comes before its follower", doc.index("PloverBody") < doc.index("PloverHead"))
import docx
d = docx.Document(p)
check("python-docx opens it and sees the styles", {"Plover Body", "Plover Head"} <= {x.style.name for x in d.paragraphs})
check("a row with Other Word settings is said plainly", rep["other"] == ["Plover Em"] and "Other Word settings" in SF.words(rep)
      and "Plover Em" in SF.words(rep), rep)
check("a font not on the PC is named, not swapped", rep["missing_fonts"] == ["Arial"] and "Arial" in SF.words(rep)
      and "Arial" in st, rep)
p2, _r = SF.make(os.path.join(out, "Plover styles.docx"), C, "Plover RFP")
check("never over another file: a free name beside it", p2 == os.path.join(out, "Plover styles (2).docx") and os.path.isfile(p))
_p, r0 = SF.make(os.path.join(out, "none.docx"), {"style_defs": {}}, "")
check("no Approved style: the file says so", r0["styles"] == [] and "No Approved style" in SF.words(r0))

# ---------------------------------------------------------------- on the Styles page: a visible button
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
pg = w.styles_page
check("Make a Word file with these styles... is a visible button on Styles", pg.b_file.text() == "Make a Word file with these styles..."
      and not pg.b_file.isHidden())
data = PRL.load(w.config_dir)
data["company"]["style_defs"] = dict(C["style_defs"]); data["company"]["book_meta"] = {"Styles": dict(C["book_meta"]["Styles"])}
PRL.save(w.config_dir, data)
k = SL.new_set(pg.lib, "Plover PL")
pg.pick_set(k["id"]); app.processEvents()
res = SV.make_file(pg, os.path.join(out, "page.docx"))
check("from the page: the set shown, its own row", res is not None and "Georgia" in zipfile.ZipFile(res[0]).read("word/styles.xml").decode()
      and "Plover Head" not in res[1]["styles"], res and res[1])
check("... and the things to know are said in a message", said and "Other Word settings" in said[-1], said)
pg.pick_set(None); app.processEvents()
res = SV.make_file(pg, os.path.join(out, "all.docx"))
check("no set picked: every Approved style", res is not None and "Plover Head" in res[1]["styles"], res and res[1])

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
