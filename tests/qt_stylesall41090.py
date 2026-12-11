"""4.109.0 offscreen: all 49 values of a style (step FS3 of claude/stationkeeper-formatting-styles-first-direction.md), and the
written forms of a Tab stops cell, a border cell and the choice columns agreed with the Stationkeeper Macros on 2026-12-03
(Nicholas, about 10:16 MT, to each of three cards: "As proposed (Recommended)"; claude/stationkeeper-column-lists-for-both-
tools.md, "Agreed 2026-12-03"). The app reads the 18 values it did not hold from a style's Word definition, shows them in
Every value, writes them in their columns of the Styles tab, writes Tab stops and the four borders in the agreed forms
and Type in Word's words, and still reads its older forms. The hand-typed cells of the macros' own fixture for 1.30.0
("Forms 1.30.0.xlsx", fictional) give the same stops and lines here as there (the same-result check owed to G7).
Fictional values only."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import openpyxl
from lxml import etree
import bookwrite as BW
import libstyle as LS
import prodrules as PRL
import standardsbook as SB
import stylelib as SL
import templatelib as TL
from prodengine.engine.ops import word_ops as WO
from PySide6.QtWidgets import QApplication

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


try:
    import stylecells as SC
except ImportError as e:                                   # before 4.109.0
    check("the forms agreed 2026-12-03 are read and written", False, e)
    print(f"QT STYLESALL FAIL ({sum(checks)}/{len(checks)})")
    sys.exit(1)

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def stops(text):
    got, bad = SC.tabs_read(text)
    return sorted((round(p, 2), k, ld) for p, k, ld in got), bad


# ---------------------------------------------------------------- 1. the same cells as the macros' 1.30.0 tests read
# test.ps1 of Stationkeeper Macros 1.30.0 (TW_Forms): positions in points, kinds 0..4 Left Center Right Decimal Bar,
# leaders 0..3 none Dots Dashes Line, ",clear" for a stop cleared.
K = {0: "left", 1: "center", 2: "right", 3: "decimal", 4: "bar"}
L = {0: "none", 1: "dot", 2: "hyphen", 3: "underscore"}
MACROS = {"0.5; 3.25 Center; 6.5 Right Dots": "36,0,0;234,1,0;468,2,1",
          "Clear 0.5; 1 Decimal Dashes; 2 Bar Line": "36,clear;72,3,2;144,4,3",
          "6.5 RIGHT dots": "468,2,1", "0.5; 1.25": "36,0,0;90,0,0", "1": "72,0,0", "6.5 right dots; 0.5": "468,2,1;36,0,0",
          '[[468.0, "right", "dot"], [36, "left", "none"], [72, "clear", "none"]]': "468,2,1;36,0,0;72,clear"}
for cell, want in MACROS.items():
    w = []
    for part in want.split(";"):
        a = part.split(",")
        w.append((float(a[0]), "clear", "none") if a[1] == "clear" else (float(a[0]), K[int(a[1])], L[int(a[2])]))
    check(f"tab stops {cell!r}: the same stops as the macros read", stops(cell) == (sorted(w), []), stops(cell))
for cell in ("6.5 Rigth", "30 Left", "Clear 0.5 Right"):
    check(f"tab stops {cell!r}: not understood, as in the macros", stops(cell)[0] == [] and stops(cell)[1], stops(cell))
check("'x; 1': the stop understood, the part not named (as the macros: [72,0,0] and x)", stops("x; 1") == ([(72.0, "left", "none")], ["x"]))
check("a blank cell: no stops", stops("") == ([], []))

MB = {"0.5, 1F3864": "0.5 1F3864", "0.5, 1f3864, Double, 4": "0.5 1F3864 double 4",
      "0.5, Automatic, dash dot dot": "0.5 AUTO dotDotDash", "1 1F3864": "1 1F3864", '[0.5, "8EA9DB"]': "0.5 8EA9DB",
      "None": "none", "none": "none"}
for cell, want in MB.items():
    check(f"border {cell!r}: the same line as the macros read", SC.border_read(cell) == want, SC.border_read(cell))
for cell in ("0.5, blue", "0.5, 1F3864, Wavy", "0.5", "0.5, 1F3864, Single, 40"):
    check(f"border {cell!r}: not understood, as in the macros", SC.border_read(cell) is None, SC.border_read(cell))

WORDS = [("Styles", "Type", "paragraph", "paragraph"), ("Styles", "Type", "LIST", "numbering"), ("Styles", "Type", "Paragrph", "Paragrph"),
         ("Styles", "Outline level", "level 3", "Level 3"), ("Styles", "Outline level", "Body text", "Body Text"),
         ("Styles", "Outline level", "3", "3"), ("Styles", "Superscript or subscript", "subscript", "Subscript"),
         ("Styles", "Theme font", "+Body", "Body"), ("Styles", "Theme font", "headings", "Headings"),
         ("Table types", "Caption position", "Below", "below"), ("Captions", "Separator", "em dash", "—"),
         ("Captions", "Separator", "-", "-"), ("Captions", "Separator", "slash", "slash")]
for sheet, col, cell, want in WORDS:
    check(f"{sheet}, {col} {cell!r}: taken as {want!r}, a word not known left as written", SC.word_in(sheet, col, cell) == want,
          SC.word_in(sheet, col, cell))

# ---------------------------------------------------------------- 2. the workbook: written in the agreed forms, read back the same
c = PRL.load(tempfile.mkdtemp())["company"]
body = {"type": "paragraph", "font": "Arial", "size": 11, "tabs": [[36.0, "left", "none"], [234.0, "center", "none"], [468.0, "right", "dot"]],
        "border_top": "0.5 1F3864", "border_bottom": "0.5 1F3864 double 4", "border_left": "none", "theme_font": "Body",
        "strike": True, "dstrike": False, "vert_align": "Subscript", "char_spacing": 0.5, "kern": 14, "char_shading": "D9E2F3", "no_proof": True,
        "outline_level": "Body Text", "no_hyphen": True, "contextual": True, "auto_update": False, "link": "Heron Body Char",
        "locked": False, "qformat": True, "semi_hidden": False, "unhide": True, "priority": 5}
c["style_defs"] = {"Heron Body": dict(body), "Heron Heavy": {"type": "paragraph", "tabs": [[468.0, "right", "heavy"]]},
                   "Heron Cleared": {"type": "paragraph", "tabs": [[36.0, "clear", "none"], [72.0, "left", "none"]]},
                   "Heron Sup": {"type": "character", "vert_align": "Superscript"}}
c["captions"][0]["separator"] = "—"
book = os.path.join(tmp, "Global Standards.xlsx")
SB.write(book, c)
wb = openpyxl.load_workbook(book)
ws = wb["Styles"]; h = [x.value for x in ws[1]]
rows = {r[h.index("Name")]: dict(zip(h, r)) for r in ws.iter_rows(min_row=2, values_only=True)}
hb = rows["Heron Body"]
check("Tab stops in the agreed form: inches, kind, leader, in Word's words", hb["Tab stops"] == "0.5; 3.25 Center; 6.5 Right Dots", hb["Tab stops"])
check("a border as width, color; with its line and distance when it is not a single line; None for a line taken away",
      (hb["Border above"], hb["Border below"], hb["Border left"]) == ("0.5, 1F3864", "0.5, 1F3864, Double, 4", "None"),
      (hb["Border above"], hb["Border below"], hb["Border left"]))
check("Type in Word's words", hb["Type"] == "Paragraph" and rows["Heron Sup"]["Type"] == "Character", (hb["Type"], rows["Heron Sup"]["Type"]))
eighteen = [lab for _k, lab, _t in SC.EXTRA]
check("the 18 columns hold the values (none written empty)", all(hb[lab] is not None for lab in eighteen),
      [lab for lab in eighteen if hb[lab] is None])
check("the 18 in their agreed words", (hb["Theme font"], hb["Outline level"], hb["Linked style"], hb["Order in the gallery"],
                                        rows["Heron Sup"]["Superscript or subscript"]) == ("Body", "Body Text", "Heron Body Char", 5, "Superscript"))
check("a stop cleared from the base: Clear and its position", rows["Heron Cleared"]["Tab stops"] == "Clear 0.5; 1", rows["Heron Cleared"]["Tab stops"])
check("a leader the agreed words do not name keeps the bracket form both tools read (nothing lost)",
      json.loads(rows["Heron Heavy"]["Tab stops"]) == [[468.0, "right", "heavy"]], rows["Heron Heavy"]["Tab stops"])
check("every agreed column still there, in the agreed order", [x for x in h if x in BW.FULL["Styles"]] == list(BW.FULL["Styles"]))
# 4.175.0 (RA1): a choice column's words are on the Allowed values tab, and its drop-down reads them from there
words = lambda f: '"' + ",".join(str(x.value) for row in wb["Allowed values"][f.split("!")[-1].replace("$", "")] for x in row) + '"'   # noqa: E731
dv = {(words(d.formula1) if "!" in (d.formula1 or "") else d.formula1): str(d.sqref) for d in ws.data_validations.dataValidation}
col = lambda n: openpyxl.utils.get_column_letter(h.index(n) + 1)       # noqa: E731
for n, words in (("Type", "Paragraph,Character,Table,List"), ("Superscript or subscript", "Superscript,Subscript"),
                 ("Theme font", "Body,Headings")):
    check(f"a drop-down on {n}", dv.get(f'"{words}"', "").startswith(f"{col(n)}2"), dv.get(f'"{words}"'))
check("Outline level's drop-down: Body Text, Level 1 to Level 9", any("Body Text" in f and "Level 9" in f for f in dv))
cw = wb["Captions"]; chh = [x.value for x in cw[1]]
check("Captions: Separator as its word", [r[chh.index("Separator")] for r in cw.iter_rows(min_row=2, values_only=True)][0] == "Em dash")
tt = wb["Table types"]; th = [x.value for x in tt[1]]
check("Table types: Caption position as its word", all(r[th.index("Caption position")] in (None, "Above", "Below")
                                                       for r in tt.iter_rows(min_row=2, values_only=True)))
res = SB.apply(c, [], SB.read(book))
sd = res["company"]["style_defs"]
check("read back: every style the same, the 18 included, and nothing marked as changed in Excel",
      all(sd[n] == c["style_defs"][n] for n in c["style_defs"]) and not res["changed"] and not res["problems"],
      ([(n, {k: (c["style_defs"][n].get(k), sd[n].get(k)) for k in set(sd[n]) | set(c["style_defs"][n]) if sd[n].get(k) != c["style_defs"][n].get(k)})
        for n in c["style_defs"] if sd[n] != c["style_defs"][n]], res["changed"]))
check("read back: the caption separator is the mark again", res["company"]["captions"][0]["separator"] == "—")

# typed in Excel: the agreed forms, the older forms, and cells not understood
ws.append([None] * len(h))
typed = {"Name": "Heron Typed", "Status": "Approved", "Type": "list", "Tab stops": "6.5 right dots; 0.5", "Border above": "1 1F3864",
         "Border below": '[0.5, "8EA9DB"]', "Border right": "0.5, Automatic, dash dot", "Outline level": "level 2"}
for k, v in typed.items():
    ws.cell(ws.max_row, h.index(k) + 1).value = v
ws.append([None] * len(h))
odd = {"Name": "Heron Odd", "Status": "Approved", "Type": "Paragraph", "Tab stops": "x; 1", "Border above": "0.5, blue",
       "Outline level": "3"}
for k, v in odd.items():
    ws.cell(ws.max_row, h.index(k) + 1).value = v
wb.save(book)
res = SB.apply(c, [], SB.read(book))
sd = res["company"]["style_defs"]
ty = sd["Heron Typed"]
check("typed: the older forms are read (lower-case words, 1 1F3864, the bracket form) and the agreed line words",
      ty.get("tabs") == [[36.0, "left", "none"], [468.0, "right", "dot"]] and ty.get("border_top") == "1 1F3864"
      and ty.get("border_bottom") == "0.5 8EA9DB" and ty.get("border_right") == "0.5 AUTO dotDash"
      and ty.get("outline_level") == "Level 2" and ty.get("type") == "numbering", ty)
od = sd["Heron Odd"]
check("a cell not understood is kept as it was written, never guessed at", od.get("tabs") == "x; 1" and od.get("border_top") == "0.5, blue"
      and od.get("outline_level") == "3", od)
spec = PRL.style_spec(dict(res["company"]))
check("... and Word gets only what is understood, as the macros put it: the stop at 1 inch, no border",
      spec["Heron Odd"].get("tabs") == [[72.0, "left", "none"]] and "border_top" not in spec["Heron Odd"], spec["Heron Odd"])
SB.write(book, res["company"])
ws2 = openpyxl.load_workbook(book)["Styles"]; h2 = [x.value for x in ws2[1]]
r2 = {r[h2.index("Name")]: dict(zip(h2, r)) for r in ws2.iter_rows(min_row=2, values_only=True)}
check("... and written back as it was written", (r2["Heron Odd"]["Tab stops"], r2["Heron Odd"]["Border above"], r2["Heron Odd"]["Outline level"])
      == ("x; 1", "0.5, blue", "3"), (r2["Heron Odd"]["Tab stops"], r2["Heron Odd"]["Border above"]))
check("the typed row written back in the agreed forms", (r2["Heron Typed"]["Tab stops"], r2["Heron Typed"]["Border right"], r2["Heron Typed"]["Type"])
      == ("0.5; 6.5 Right Dots", "0.5, Automatic, Dash dot", "List"), (r2["Heron Typed"]["Tab stops"], r2["Heron Typed"]["Border right"]))

# ---------------------------------------------------------------- 3. Word: the 18 read from a style; a border's line written and read
STYLES = f"""<w:styles xmlns:w="{W}">
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="HeronHead"><w:name w:val="Heron Head"/><w:basedOn w:val="Normal"/>
 <w:link w:val="HeronEmphasis"/><w:autoRedefine/><w:uiPriority w:val="9"/><w:semiHidden/><w:unhideWhenUsed/><w:qFormat/><w:locked/>
 <w:pPr><w:outlineLvl w:val="0"/><w:suppressAutoHyphens/><w:contextualSpacing/>
  <w:pBdr><w:top w:val="double" w:sz="4" w:space="4" w:color="1F3864"/><w:bottom w:val="single" w:sz="8" w:space="1" w:color="1F3864"/></w:pBdr></w:pPr>
 <w:rPr><w:rFonts w:asciiTheme="majorHAnsi" w:hAnsiTheme="majorHAnsi"/><w:strike/><w:spacing w:val="10"/><w:kern w:val="28"/>
  <w:shd w:val="clear" w:color="auto" w:fill="D9E2F3"/><w:noProof/></w:rPr></w:style>
<w:style w:type="character" w:customStyle="1" w:styleId="HeronEmphasis"><w:name w:val="Heron Emphasis"/><w:link w:val="HeronHead"/>
 <w:rPr><w:vertAlign w:val="superscript"/><w:dstrike/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="HeronNote"><w:name w:val="Heron Note"/><w:link w:val="HeronNoteChar"/></w:style>
</w:styles>"""
root = etree.fromstring(STYLES.encode())
s = root.find(f"{{{W}}}style[@{{{W}}}styleId='HeronHead']")
import prodlearn as PL
d = PL.style_definition(root, s, {})
want = {"theme_font": "Headings", "strike": True, "char_spacing": 0.5, "kern": 14, "char_shading": "D9E2F3", "no_proof": True,
        "outline_level": "Level 1", "no_hyphen": True, "contextual": True, "auto_update": True, "link": "Heron Emphasis",
        "locked": True, "qformat": True, "semi_hidden": True, "unhide": True, "priority": 9}
full = dict(d, **SC.extras(s, lambda sid: WO._name_of(root, sid)))
check("the 18 read from the style's own Word definition", {k: full.get(k) for k in want} == want, {k: full.get(k) for k in want})
check("a learned standard holds the 16 a template made from it carries: Theme font and Linked style stay with a library version",
      {k: d.get(k) for k in want if k not in ("theme_font", "link")} == {k: v for k, v in want.items() if k not in ("theme_font", "link")}
      and "theme_font" not in d and "link" not in d, sorted(d))
check("a double line keeps its line and its distance; a single line reads as before",
      d.get("border_top") == "0.5 1F3864 double 4" and d.get("border_bottom") == "1 1F3864", (d.get("border_top"), d.get("border_bottom")))
cs = root.find(f"{{{W}}}style[@{{{W}}}styleId='HeronEmphasis']")
check("a character style: superscript and double strikethrough", SC.extras(cs).get("vert_align") == "Superscript" and SC.extras(cs).get("dstrike") is True)
check("Word's own '<name> Char' pair is not recorded (learning leaves those character styles out)",
      "link" not in SC.extras(root.find(f"{{{W}}}style[@{{{W}}}styleId='HeronNote']")))
check("a definition kept alone (no file) names the linked style by the library's names",
      SC.extras_of_xml(etree.tostring(s, encoding="unicode"), {"HeronEmphasis": "Heron Emphasis"}.get)["link"] == "Heron Emphasis")
s2 = root.find(f"{{{W}}}style[@{{{W}}}styleId='Normal']")
WO.set_more_props(root, s2, {"border_top": "0.5 1F3864 dotDotDash 3", "border_left": "1 1F3864", "tabs": [[36.0, "clear", "none"], [72.0, "right", "dot"]]})
b = s2.find(f"{{{W}}}pPr/{{{W}}}pBdr/{{{W}}}top")
check("a typed Dash dot dot line, 3 pt from the text, reaches Word", (b.get(f"{{{W}}}val"), b.get(f"{{{W}}}sz"), b.get(f"{{{W}}}space")) == ("dotDotDash", "4", "3"))
bl = s2.find(f"{{{W}}}pPr/{{{W}}}pBdr/{{{W}}}left")
check("a line with no kind given is single, 1 pt from the text, as before", (bl.get(f"{{{W}}}val"), bl.get(f"{{{W}}}space")) == ("single", "1"))
check("... and reads back the same", WO.effective(root, s2, "border_top") == "0.5 1F3864 dotDotDash 3")
tv = [t.get(f"{{{W}}}val") for t in s2.findall(f"{{{W}}}pPr/{{{W}}}tabs/{{{W}}}tab")]
check("a stop cleared from the base reaches Word as a cleared stop", tv == ["clear", "right"], tv)
check("a cleared stop alone is not a change to make again", WO._same_value("tabs", [[72.0, "right", "dot"]], [[36.0, "clear", "none"], [72.0, "right", "dot"]]))

s3 = root.find(f"{{{W}}}style[@{{{W}}}styleId='HeronNote']")
put = {k: v for k, v in want.items() if k != "link"}
WO.op_styles  # the template maker's way in; the values written by the engine read back the same
from prodengine.engine.ops import style_extras as SE
SE.write(s3, put, {"major": "Heron Sans", "minor": "Heron Serif"})
check("the 18 written to a style read back the same (all but Linked style, never set)", {k: SE.read(s3).get(k) for k in put} == put,
      {k: (SE.read(s3).get(k), v) for k, v in put.items() if SE.read(s3).get(k) != v})
check("... and nothing more is needed", SE.needs(s3, put, {"major": "Heron Sans"}) == {}, SE.needs(s3, put, {"major": "Heron Sans"}))
check("a theme font is not set in a file whose theme does not name the style's font (it keeps the font by its name)",
      "theme_font" not in SE.needs(s2, {"theme_font": "Headings", "font": "Arial"}, {"major": "Heron Sans"})
      and "theme_font" not in SE.needs(s2, {"theme_font": "Headings"}, {}))

# ---------------------------------------------------------------- 4. the library: kept versions get the 18 once; Every value shows 49
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
lib = TL.Library(cfg)
fresh = dict(full, _xml=etree.tostring(s, encoding="unicode"), _from="heron.docx")   # as read_styles reads it
old = {k: v for k, v in fresh.items() if k not in SC.KEYS}          # as a version kept before 4.109.0
lib.add("style", "Heron Emphasis", {"type": "character", "_xml": etree.tostring(cs, encoding="unicode")}, source="heron.docx")
it, _st = lib.add("style", "Heron Head", old, source="heron.docx")
lib.items[-1].pop("x49", None); lib.save()
lib2 = TL.Library(cfg)
it2 = lib2.get(it["id"])
v2 = lib2.values(it2)
check("a version kept before 4.109.0 gets the 18 from the Word definition it keeps, once", all(v2.get(k) == want[k] for k in want)
      and it2.get("x49") == 1, {k: v2.get(k) for k in want})
check("... so the same style read again from its file is the same version, not a new one", lib2.match("style", "Heron Head", fresh)[0] == "same",
      lib2.match("style", "Heron Head", fresh)[0])
check("Every value lists all 49", len(LS.PROPS) == 49 and [k for k, _l, _t in LS.PROPS][-18:] == list(SC.KEYS))
app = QApplication([])
from skqt.libedit import StyleEditor
ed = StyleEditor()
ed.set_item(lib2, it2, v2)
check("Every value: 49 rows, the 18 shown and not changed here", ed.t.rowCount() == 49
      and all(not ed.widgets[k][0].isEnabled() for k in SC.KEYS) and ed.widgets["outline_level"][0].text() == "Level 1"
      and ed.widgets["strike"][0].text() == "On", (ed.t.rowCount(), ed.widgets["outline_level"][0].text()))
check("... their Reset off, and they are the style's own", all(not ed.widgets[k][3].isEnabled() for k in SC.KEYS)
      and ed.where("outline_level") == "Set here")

import stylestock as SK
check("Kept in (FS1): a row written before 4.109.0, with none of the 18, does not differ from a version that holds them",
      SK.differs(dict(v2), {k: x for k, x in v2.items() if k not in SC.KEYS}) == [])
check("... and a row that holds one is compared", [x[0] for x in SK.differs(dict(v2), dict(v2, priority=3))] == ["Order in the gallery"])
import formats as F
check("the workbook says format 5, so a copy before 4.109.0 refuses it and says to update (at Nicholas's word, 2026-12-03)",
      SB.FORMAT == 5 == F.number("Company Standards workbook") and SB.disk_format(book) == 5)

print(f"QT STYLESALL {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
