"""QP-4 to QP-6, the app's half (open item 269): the effort data the Word macros read holds the effort's Quick Parts and
its table designs, read from the template just made. A design has the rows, fills, edges, widths, styles and typed looks
of the table Quick Part, never a Word table style; a rename, a changed part, a template used and a numbering rule each
reach it. Fictional files."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
from lxml import etree
import app_gui as A
import effort as E, effortdata as ED, partdata as PD, partmark as PM, prodquickparts as QP, prodrules as PRL, tabledesign as TD
import templatelib as TL, templatereg as TR, workspace as WS
from _qpfixture import W, part
from _partsfixture import fld, put, st, t

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


NSW = f'xmlns:w="{W}"'
CAPT = t("Table ") + fld(r"SEQ Table \* ARABIC", "1") + t(". Hours by site")


def tc(text, style="TT9", fill="", span=1, rpr="", ppr="", edge="", va=""):
    tcp = (f'<w:gridSpan w:val="{span}"/>' if span > 1 else "") + (f"<w:tcBorders>{edge}</w:tcBorders>" if edge else "") + \
          (f'<w:shd w:val="clear" w:fill="{fill}"/>' if fill else "") + (f'<w:vAlign w:val="{va}"/>' if va else "")
    body = text if text.startswith("<") else f'<w:r>{"<w:rPr>" + rpr + "</w:rPr>" if rpr else ""}<w:t>{text}</w:t></w:r>'
    return f'<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/>{tcp}</w:tcPr><w:p><w:pPr><w:pStyle w:val="{style}"/>{ppr}</w:pPr>{body}</w:p></w:tc>'


def tr(*cells, pr=""):
    return f'<w:tr>{"<w:trPr>" + pr + "</w:trPr>" if pr else ""}{"".join(cells)}</w:tr>'


BOX = '<w:tblBorders><w:top w:val="single" w:sz="8" w:color="1F3864"/><w:bottom w:val="single" w:sz="8" w:color="1F3864"/><w:insideH w:val="dotted" w:sz="4" w:color="auto"/></w:tblBorders>'
TBL = (f'<w:tbl><w:tblPr><w:tblStyle w:val="Grid9"/><w:tblW w:w="9000" w:type="dxa"/><w:jc w:val="center"/>{BOX}<w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr>'
       '<w:tblGrid><w:gridCol w:w="4500"/><w:gridCol w:w="2700"/><w:gridCol w:w="1800"/></w:tblGrid>'
       + tr(tc(CAPT, "Cap7", "1F3864", 3))
       + tr(tc("Item", "TH1", "D9E2F3", rpr="<w:b/>", va="center"), tc("Site", "TH1", "D9E2F3"), tc("Hours", "TH1", "D9E2F3", ppr='<w:jc w:val="right"/>'), pr='<w:cantSplit/><w:trHeight w:val="360"/><w:tblHeader/>')
       + tr(tc("a"), tc("b"), tc("1", ppr='<w:jc w:val="right"/>')) + tr(tc("c", fill="F2F2F2"), tc("d", fill="F2F2F2"), tc("2", fill="F2F2F2"))
       + tr(tc("e"), tc("f"), tc("3")) + tr(tc("Total", rpr="<w:b/>", edge='<w:top w:val="double" w:sz="6" w:color="000000"/>'), tc(""), tc("6", rpr="<w:b/>")) + "</w:tbl><w:p/>")
STYLES = [st("Cap7", "caption"), st("TT9", "Table Text", '<w:rPr><w:sz w:val="16"/></w:rPr>'), st("TH1", "Table Header", '<w:rPr><w:sz w:val="18"/></w:rPr>', "TT9"),
          st("Grid9", "Kestrel Grid", '<w:tblPr><w:tblBorders><w:insideV w:val="single" w:sz="4" w:color="808080"/></w:tblBorders></w:tblPr>', typ="table")]


def kestrel(path, tbl=TBL, foot="Page"):
    x = part("Labor table", "Tables", "tbls", "@@", "A1111111-1111-1111-1111-111111111111")
    x = x[:x.index("<w:docPartBody>")] + f"<w:docPartBody>{tbl}</w:docPartBody>" + x[x.index("</w:docPartBody>") + len("</w:docPartBody>"):]
    put(path, [x, part("Page footer", "Footers", "ftrs", foot, "A2222222-2222-2222-2222-222222222222")], STYLES)


# ---- the design of a table
styles = {s.get(f"{{{W}}}styleId"): s for s in etree.fromstring(f"<w:styles {NSW}>{''.join(STYLES)}</w:styles>")}
names = {"Cap7": "Caption", "TT9": "Table Text", "TH1": "Table Header"}
d = TD.read(etree.fromstring(f"<w:body {NSW}>{TBL}</w:body>")[0], names, styles)
rows = {r["role"]: r for r in d["rows"]}
check("the rows' roles: caption, header, body, the second look, total", [r["role"] for r in d["rows"]] == ["caption", "header", "body", "band", "total"], [r["role"] for r in d["rows"]])
check("columns, their widths as shares, and where the table stands", (d["columns"], d["widths"], d["align"]) == (3, [50.0, 30.0, 20.0], 1), d)
check("its own width in points, and the edge under its last row", d["width"] == "450" and d["foot"] == ["1|8|1F3864"] * 3, (d["width"], d["foot"]))
check("the cells' margins in points", d["margins"] == {"top": 0.0, "left": 4.0, "bottom": 0.0, "right": 4.0}, d["margins"])
cap = rows["caption"]["cells"][0]
check("the caption row: one cell over all columns, its style and fill", (cap["span"], cap["style"], cap["fill"]) == (3, "Caption", "1F3864"), cap)
h = rows["header"]
check("the header row repeats, stays together and has its height", (h["repeat"], h["keep"], h["height"]) == (True, True, 18.0), h)
check("a typed look over the style is kept, and only that", h["cells"][0].get("bold") is True and "size" not in h["cells"][0] and "bold" not in h["cells"][1], h["cells"])
check("alignment, and the place in the cell", (h["cells"][0]["valign"], h["cells"][2]["align"]) == (1, 2))
b = rows["body"]["cells"]
check("the edges come from the table, and from its old table style as edges", b[0]["bottom"] == "2|4|" and b[0]["right"] == "1|4|808080" and b[0]["left"] == "0", b[0])
check("the outer edges are the table's own", cap["top"] == "1|8|1F3864" and rows["total"]["cells"][0]["bottom"] == "1|8|1F3864", (cap, rows["total"]["cells"][0]))
check("a cell's own edge wins", rows["total"]["cells"][0]["top"] == "7|6|000000", rows["total"]["cells"][0])
check("no Word table style is named, and none of the words are in it", "Grid" not in json.dumps(d) and "Item" not in json.dumps(d) and "Hours" not in json.dumps(d))
plain = TD.read(etree.fromstring(f'<w:body {NSW}><w:tbl><w:tblPr/><w:tblGrid><w:gridCol w:w="100"/></w:tblGrid>{tr(tc("Risk"))}{tr(tc("x"))}{tr(tc("Note: made up"))}</w:tbl></w:body>')[0], names, styles)
check("a width as a share of the text; one left to Word is the columns' total", [TD._width(etree.fromstring(f'<w:tblW {NSW} w:w="{w}" w:type="{k}"/>'), 2000) for w, k in (("5000", "pct"), ("90%", "pct"), ("0", "auto"))] == ["100%", "90%", "100"] and plain["width"] == "5", plain["width"])
check("no caption row: the first row is the header; a note at the end is a note", [r["role"] for r in plain["rows"]] == ["header", "body", "note"], [r["role"] for r in plain["rows"]])

# ---- in the effort data
cfg = A.CONFIG_DIR
ED_DIR = os.path.join(tmp, "Kestrel"); os.makedirs(ED_DIR)
LIST = os.path.join(ED_DIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
ws = WS.Workspace(WS.data_dir_for(LIST), "Kestrel")
src = os.path.join(tmp, "Parts.docx"); kestrel(src)


def add(lib, path):
    k = lib.keep_file(path, os.path.basename(path)); out = {}
    for e in QP.read(path):
        out[e["name"]] = lib.add("quickpart", e["name"], {"entry": e["name"], "category": e["category"], "gallery": e["gallery"], "source": k, "source_sha": k}, source=os.path.basename(path))[0]["id"]
    return out


lib = TL.Library(cfg); ids = add(lib, src)


def data(**kw):
    r = ED.publish(cfg, ws, LIST, "Kestrel", "4.343.0", **kw)
    with open(os.path.join(ED.folder(LIST), "designs", "designs.json"), encoding="utf-8") as f:
        return r, json.load(f)


r, x = data()
part_of = {p["name"]: p for p in x["quick_parts"]}
check("every Quick Part of the effort's set is in it, with its kind and menu", {n: (p["kind"], p["category"], p["gallery"]) for n, p in part_of.items()} ==
      {"Labor table": ("Table", "Tables", "tbls"), "Page footer": ("Footer", "Footers", "ftrs")}, part_of)
check("each with the number a placed one carries", part_of["Labor table"]["part"] == PM.short(lib.get(ids["Labor table"]).get("family") or ids["Labor table"]) and len(part_of["Labor table"]["look"]) == 8)
des = x["table_designs"]
check("the table Quick Part is a design under the same number", len(des) == 1 and des[0]["part"] == part_of["Labor table"]["part"] and des[0]["columns"] == 3, des)
check("... its styles are the template's own names", [c["style"] for c in des[0]["rows"][0]["cells"]] == ["Caption"] and des[0]["rows"][2]["cells"][0]["style"] == "Table Text", des[0]["rows"])
tab = next(c for c in x["captions"] if c["label"] == "Table" and c["part"] == "body")
check("the caption rules, with the fields Word gets", tab["number_field"].startswith("SEQ Table") and tab["after"] == ".\t" and tab["chapter_field"].startswith("STYLEREF 1"), tab)
check("the page number rules, and where each part starts", {"part": "body", "starts": "style", "styles": ["Heading 1"], "chapter_style": "Heading 1", "format": "decimal", "chapter_level": 1, "separator": "hyphen", "restart": "each", "start_at": 1}
      in x["page_numbers"] and x["page_numbers"][0]["starts"] == "first" and x["page_numbers"][0]["format"] == "", x["page_numbers"])
check("no template made yet: no document counts as on one", x["templates"] == [])
check("nothing changed, nothing published", ED.publish(cfg, ws, LIST, "Kestrel", "4.343.0") is None)
TR.note_on_effort(ws, "Kestrel Volume I", {"v": 1, "file": "x.dotx", "at": ""})
r, x = data()
check("a template the effort used is one its documents may be on", x["templates"] == ["Kestrel Volume I"] and "template" not in r["written"], (r, x["templates"]))
lib = TL.Library(cfg); lib.rename(ids["Labor table"], "Kestrel Hours Table")
r, x2 = data()
new = next(p for p in x2["quick_parts"] if p["kind"] == "Table")
check("a rename reaches it: the new name, the old one beside it, the same number and look", new["name"] == "Kestrel Hours Table" and new["was"] == ["Labor table"]
      and (new["part"], new["look"]) == (des[0]["part"], des[0]["look"]) and x2["table_designs"][0]["name"] == "Kestrel Hours Table", new)
two = os.path.join(tmp, "Parts2.docx"); kestrel(two, TBL.replace("D9E2F3", "C00000"))
lib = TL.Library(cfg); k = lib.keep_file(two, "Parts2.docx")
v = dict(lib.values(lib.get(ids["Labor table"])), source=k, source_sha=k)
lib.save_version(ids["Labor table"], v, label="red")
r, x3 = data()
now = x3["table_designs"][0]
check("a changed Quick Part: the same number, another look, the new fill", now["part"] == des[0]["part"] and now["look"] != des[0]["look"] and now["rows"][1]["cells"][0]["fill"] == "C00000", now["rows"][1])
man = ED.read_manifest(LIST)
check("the manifest lists it with its size, so a half-synced folder is noticed", next(p for p in man["parts"] if p["key"] == "designs")["bytes"] == os.path.getsize(os.path.join(ED.folder(LIST), "designs", "designs.json")))
print(f"{sum(checks)}/{len(checks)} passed"); sys.exit(0 if all(checks) else 1)
