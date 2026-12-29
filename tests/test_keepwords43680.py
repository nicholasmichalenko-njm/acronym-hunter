"""4.368.0 (open items D86 and D87): a requirement that starts with "=" stays words in the matrix workbook and in the export,
and is still there when the matrix is opened again; a word that is neither yes nor no in the rules workbook changes nothing;
a deck's bullets and table cells are read whatever way the file writes them. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import xml.etree.ElementTree as ET
import app_gui as A
import compliance as C, matrixdesign as MD, ruleset as RS, techdeck as TD
from openpyxl import load_workbook

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


# ---- the matrix
WORDS = ["=1+1", "= provide two radios for Kestrel", "#N/A", "=The offeror shall provide a plan.", "The offeror shall provide a plan."]
p = os.path.join(tmp, "Kestrel_Matrix.xlsx")
M = C.Matrix(p, "Kestrel")
for i, t in enumerate(WORDS, 1):
    it = {f: "" for f in C.FIELD.values()}
    it.update(id=f"R-{i}", text=t, decision="Keep", type="Requirement", file="kestrel.docx", page=None, compound=False, key=C.text_key(t))
    M.items.append(it)
M.items[0]["notes" if "notes" in M.items[0] else "owner"] = "=SUM(A1:A9)"
M.sources = [["=kestrel.docx", "", "", ""]]
M.save()


def formulas(path):
    wb = load_workbook(path)
    return [(ws.title, c.coordinate, c.value) for ws in wb for row in ws.iter_rows() for c in row if c.data_type == "f"]


check("nothing in the matrix workbook is a formula", formulas(p) == [], formulas(p))
L = C.Matrix(p).load()
check("every requirement is there when it is opened again", [x["text"] for x in L.items] == WORDS, [x["text"] for x in L.items])
L.save()
check("... and after another save", [x["text"] for x in C.Matrix(p).load().items] == WORDS)
cell = next(c for row in load_workbook(p).worksheets[0].iter_rows() for c in row if c.value == "=1+1")
check("... Excel keeps it as words when somebody edits the cell", cell.quotePrefix)
check("... with the look of its row", cell.alignment.wrap_text and cell.fill.fgColor.rgb.endswith("E7F6EC"), cell.fill.fgColor.rgb)
out = MD.export(M, os.path.join(tmp, "Kestrel_export.xlsx"), MD.default("sentences"), "Kestrel")
vals = [str(c.value) for ws in load_workbook(out["path"]) for row in ws.iter_rows() for c in row if c.value]
check("the exported matrix holds the words", all(any(w in v for v in vals) for w in WORDS), vals[:40])
check("... and no formula", formulas(out["path"]) == [], formulas(out["path"]))

# ---- the rules workbook
cfg = A.CONFIG_DIR
rows = {x["ID"]: x for x in RS.sheet_rows(cfg)}
one = "serial_comma"
check("a word that is neither yes nor no in On or Slides changes nothing",
      RS.read_rows(cfg, [dict(rows[one], On="Oui", Slides="Perhaps")]) == [] and RS.get(cfg, one)["on"] and RS.get(cfg, one)["slides"])
sw = next(x for x in RS.rules(cfg) if x["kind"] == RS.SWITCH)
check("... nor for a switch", RS.read_rows(cfg, [dict(rows[sw["id"]], On="Maybe")]) == [] and RS.get(cfg, sw["id"])["on"] == sw["on"])
for no in ("No", " off ", "FALSE", False, 0):
    RS.set_on(cfg, one, True)
    check(f"... {no!r} still turns it off", RS.read_rows(cfg, [dict(rows[one], On=no)]) == [one] and not RS.get(cfg, one)["on"])
check("... and yes turns it on", RS.read_rows(cfg, [dict(rows[one], On="Yes")]) == [one] and RS.get(cfg, one)["on"])

# ---- a deck
NS = f'xmlns:a="{TD._q("a", "x")[1:].split("}")[0]}" xmlns:p="{TD._q("p", "x")[1:].split("}")[0]}"'


def shape(ph, lst="", text="Two radios"):
    return (f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="4" name="B"/><p:nvPr><p:ph {ph}/></p:nvPr></p:nvSpPr>'
            f'<p:txBody><a:lstStyle>{lst}</a:lstStyle><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>')


BULLET = '<a:lvl1pPr><a:buChar char="-"/></a:lvl1pPr>'
PLAIN = "<a:lvl1pPr><a:buNone/></a:lvl1pPr>"


def listed(slide_ph, *layout):
    lay = ET.fromstring(f"<p:x {NS}>" + "".join(layout) + "</p:x>")
    mas = ET.fromstring(f"<p:x {NS}><p:txStyles><p:bodyStyle>{BULLET}</p:bodyStyle></p:txStyles></p:x>")
    sp = ET.fromstring(shape(slide_ph))
    return TD._Bullets(lay, mas).of(sp, TD._ph(sp), sp.find(f".//{TD._q('a', 'p')}"))


check("a body with no number is not taken for the title", bool(listed('type="body"', shape('type="title"', PLAIN), shape('type="body"', BULLET))))
check("... with no body in the layout, the master's bullets", bool(listed('type="body"', shape('type="title"', PLAIN))))
check("as PowerPoint writes it: matched by number, whatever its type", listed('idx="1"', shape('type="title"', BULLET), shape('type="body" idx="1"', PLAIN)) in (False, None, ""))
check("a title is still never a list", not listed('type="title"', shape('type="title"')))


class R(TD._Reader):
    def __init__(self):
        self.got = []

    def body(self, tx, sid, kind, **kw):
        self.got.append("".join(t.text for t in tx.iter(TD._q("a", "t"))))


def cell_xml(attr, text):
    return f'<a:tc {attr}><a:txBody><a:p><a:r><a:t>{text}</a:t></a:r></a:p></a:txBody></a:tc>'


r = R()
r.table(ET.fromstring(f"<a:tbl {NS}><a:tr>" + cell_xml("", "one") + cell_xml('hMerge="0" vMerge="false"', "two") + cell_xml('hMerge="1"', "three")
                      + cell_xml('vMerge="true"', "four") + "</a:tr></a:tbl>"), 1)
check("a table cell marked as not merged is read; a merged one is not", r.got == ["one", "two"], r.got)

print(f"{sum(checks)}/{len(checks)}")
if not all(checks):
    print("KEEP WORDS FAIL"); sys.exit(1)
print("KEEP WORDS PASS")
