"""4.175.0 (RA1, claude/stationkeeper-the-record-and-the-app-direction.md, 5d; Nicholas's card answer of 2026-12-10
16:39 MT, "Refuse it, and the app lists misses"): a standards workbook accepts only what the tools understand.
- Every choice and switch column refuses a typed word that is not on its list (the drop-down's error is on) and the
  message names the allowed words; number columns have limits with the unit in the message.
- The allowed words live on one tab, Allowed values, written by the app and read by the drop-downs.
- When the app reads the workbook, each cell it could not use is listed by tab, row and column, with what was typed
  and what is allowed. The cell is never changed. A column of the person's own is never checked.
Fictional values only."""
import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import openpyxl
import bookguard as BG
import bookmerge as BM
import bookwrite as BW
import prodrules as PRL
import standardsbook as SB

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


# ------------------------------------------------------------------ what a column accepts
a = BG.accepts("Styles", "Alignment")
check("a choice column: its words, from the list the drop-downs use", a and a["kind"] == "choice"
      and a["words"] == BW.choices("Styles", "Alignment") == ("Left", "Centered", "Right", "Justified"), a)
check("a switch column", (BG.accepts("Styles", "Bold") or {}).get("kind") == "switch")
n = BG.accepts("Styles", "Size (pt)")
check("a number column: limits and the unit", n and n["kind"] == "number" and (n["lo"], n["hi"], n["unit"]) == (1, 1638, "pt"), n)
m = BG.accepts("Page setups", "Top margin (in)")
check("a margin is in inches, 0 to 22", m and (m["lo"], m["hi"], m["unit"]) == (0, 22, "in"), m)
check("a text column accepts anything", BG.accepts("Styles", "Font") is None and BG.accepts("Styles", "Notes") is None)
check("a column of the person's own is not known", BG.accepts("Styles", "Heron notes") is None)
check("a tab of the person's own is not known", BG.accepts("Heron tab", "Status") is None)
check("what is allowed, in words: a choice", BG.says("Styles", "Alignment") == "Left, Centered, Right or Justified", BG.says("Styles", "Alignment"))
check("what is allowed, in words: a switch", BG.says("Styles", "Bold") == "TRUE or FALSE", BG.says("Styles", "Bold"))
check("what is allowed, in words: a number with its unit", BG.says("Styles", "Size (pt)") == "a number from 1 to 1638 (pt)", BG.says("Styles", "Size (pt)"))
check("every message fits Excel's 255 characters", all(len(BG.message(s, c)) <= 255 for s, cs in BW.FULL.items() for c in cs if BG.accepts(s, c)))

# ------------------------------------------------------------------ what the reader understands is never refused
ok = BG.understood
check("the listed word", ok("Styles", "Alignment", "Justified"))
check("any letter case, and spaces", ok("Styles", "Alignment", "  justified ") and ok("Styles", "Status", "draft"))
check("an older word the app still reads", ok("Styles", "Alignment", "both") and ok("Styles", "Line rule", "exact")
      and ok("Styles", "Theme font", "+Body") and ok("Styles", "Outline level", "level 3") and ok("Captions", "Separator", "-"))
check("a word not on the list", not ok("Styles", "Alignment", "Middle") and not ok("Styles", "Status", "Aproved")
      and not ok("Styles", "Outline level", "3"))
check("a switch: TRUE, FALSE, or Excel's own yes and no", ok("Styles", "Bold", True) and ok("Styles", "Bold", "false") and not ok("Styles", "Bold", "maybe"))
check("a number inside its limits", ok("Styles", "Size (pt)", 11) and ok("Styles", "Size (pt)", "11.5"))
check("= and the name of a row on the Settings tab", ok("Table looks", "Size (pt)", "=table_size") and ok("Table looks", "Size (pt)", "=table_size", {"table_size"})
      and not ok("Table looks", "Size (pt)", "=heron_size", {"table_size"}) and not ok("Table looks", "Size (pt)", "=1+1"))
check("a number outside its limits, and words in a number column", not ok("Styles", "Size (pt)", 0) and not ok("Styles", "Size (pt)", 2000)
      and not ok("Styles", "Size (pt)", "eleven") and not ok("Page setups", "Top margin (in)", 30))
check("a written form: tab stops and a border", ok("Styles", "Tab stops", "0.5; 3.25 Center") and not ok("Styles", "Tab stops", "6.5 Rigth")
      and ok("Styles", "Border above", "0.5, 1F3864") and ok("Styles", "Border above", "None") and not ok("Styles", "Border above", "0.5, blue"))
check("4.380.0: a bare number is read as its text: a position for a tab stop, never a whole border (as the macros read it)",
      ok("Styles", "Tab stops", 6.5) and not ok("Styles", "Tab stops", 30) and not ok("Styles", "Border above", 0.5) and not ok("Styles", "Border above", True))
check("a blank cell is never refused", ok("Styles", "Alignment", None) and ok("Styles", "Size (pt)", "  "))

# ------------------------------------------------------------------ the workbook the app writes
d = tempfile.mkdtemp()
c = PRL.load(d)["company"]
c["style_defs"] = {"Heron Body": {"type": "paragraph", "font": "Arial", "size": 11, "jc": "both", "line": 13, "line_rule": "exact"},
                   "Heron Note": {"type": "paragraph", "size": 9, "bold": True}}
p = os.path.join(d, "Global Standards.xlsx")
SB.write(p, c, [], lists={"Phrases": (("Phrase", "Level", "Use instead", "Why"), [{"Phrase": "utilize", "Level": "Avoid", "Use instead": "use", "Why": ""}])})
wb = openpyxl.load_workbook(p)
check("the Allowed values tab is written", BG.TAB in wb.sheetnames, wb.sheetnames)
av = wb[BG.TAB]
head = [x.value for x in av[1]]
check("its first columns say the tab, the column and what it accepts", head[:3] == ["Tab", "Column", "What it accepts"], head)
rows = {(r[0].value, r[1].value): r for r in av.iter_rows(min_row=2)}
r = rows.get(("Styles", "Alignment"))
check("a choice column's row holds its words, one a cell", r is not None and [x.value for x in r[3:7]] == ["Left", "Centered", "Right", "Justified"]
      and r[2].value == "Left, Centered, Right or Justified", r and [x.value for x in r])
r = rows.get(("Styles", "Size (pt)"))
check("a number column's row says its limits", r is not None and r[2].value == "a number from 1 to 1638 (pt)", r and [x.value for x in r])
check("only columns the tab has are listed", ("Styles", "Orientation") not in rows and ("Page setups", "Orientation") in rows)

ws = wb["Styles"]
h = [x.value for x in ws[1]]
dvs = ws.data_validations.dataValidation


def dv_of(sheet, col):
    w = wb[sheet]
    hh = [x.value for x in w[1]]
    letter = openpyxl.utils.get_column_letter(hh.index(col) + 1)
    return next((x for x in w.data_validations.dataValidation if f"{letter}2" in str(x.sqref)), None)


x = dv_of("Styles", "Alignment")
check("a choice column's drop-down reads the Allowed values tab", x is not None and x.type == "list" and "'Allowed values'!" in (x.formula1 or ""), x and x.formula1)
ref = (x.formula1 or "").split("!")[-1].replace("$", "")
check("and the cells it points at hold the words", [cc.value for row in av[ref] for cc in row] == ["Left", "Centered", "Right", "Justified"], ref)
check("Excel refuses a word not on the list, and says what is allowed", x.showErrorMessage and x.errorStyle in (None, "stop")
      and "Left, Centered, Right or Justified" in (x.error or "") and "Alignment" in (x.error or ""), x.error)
check("a blank cell is allowed", x.allowBlank)
check("the message's title fits Excel's 32 characters", all(len(v.errorTitle or "") <= 32 for v in dvs))
x = dv_of("Styles", "Size (pt)")
letter = openpyxl.utils.get_column_letter(h.index("Size (pt)") + 1)
check("a number column has limits (and takes = and a Settings name, as the Table looks tab writes)", x is not None and x.type == "custom"
      and x.formula1 == f'IF(_xlfn.ISFORMULA({letter}2),TRUE,OR(AND(ISNUMBER({letter}2),{letter}2>=1,{letter}2<=1638),LEFT({letter}2,1)="="))' and x.showErrorMessage, x and (x.type, x.formula1))
check("and its message names the unit", "1 to 1638 (pt)" in (x.error or ""), x.error)
x = dv_of("Styles", "Bold")
check("a switch refuses anything but TRUE and FALSE", x is not None and x.showErrorMessage and "TRUE or FALSE" in (x.error or ""))
x = dv_of("Phrases", "Status")
check("a small list's Status has the guard too", x is not None and x.showErrorMessage)
check("no sheet is locked", not any(w.protection.sheet for w in wb.worksheets))

# ------------------------------------------------------------------ what the app wrote, it can use
got = SB.read(p)
check("the app's own workbook has no cell it could not use", got.get("refused") == [], got.get("refused"))
check("the Allowed values tab is the tools' own: never merged row by row", BG.TAB in BM.APP_ONLY)
res = SB.apply(c, [], got)
check("and it reads back with no problem and no column of the person's own", not res["problems"] and BG.own_count(res["own_cols"], BG.tabs()) == 0, (res["problems"], res["own_cols"]))

# ------------------------------------------------------------------ cells the app could not use
ws = wb["Styles"]
names = {ws.cell(i, h.index("Name") + 1).value: i for i in range(2, ws.max_row + 1)}
ws.cell(names["Heron Body"], h.index("Alignment") + 1).value = "Middle"
ws.cell(names["Heron Body"], h.index("Size (pt)") + 1).value = 4000
ws.cell(names["Heron Note"], h.index("Bold") + 1).value = "maybe"
ws.cell(names["Heron Note"], h.index("Status") + 1).value = "Aproved"
ws.cell(1, ws.max_column + 1).value = "Heron notes"                      # a column of his own
ws.cell(names["Heron Note"], ws.max_column).value = "anything at all"
own = wb.create_sheet("Heron tab"); own.append(["Status", "Size (pt)"]); own.append(["whatever", "big"])
ps = wb["Page setups"]; ph = [x.value for x in ps[1]]
ps.cell(2, ph.index("Top margin (in)") + 1).value = "one inch"
wb.save(p)
got = SB.read(p)
ref = {(r["tab"], r["row"], r["column"]): r for r in got["refused"]}
check("each cell is listed by tab, row and column", set(ref) == {("Styles", names["Heron Body"], "Alignment"), ("Styles", names["Heron Body"], "Size (pt)"),
                                                                 ("Styles", names["Heron Note"], "Bold"), ("Styles", names["Heron Note"], "Status"),
                                                                 ("Page setups", 2, "Top margin (in)")}, sorted(ref))
r = ref.get(("Styles", names["Heron Body"], "Alignment")) or {}
check("with what was typed and what is allowed", r.get("typed") == "Middle" and r.get("allowed") == "Left, Centered, Right or Justified", r)
check("and the row's name, to find it by", r.get("name") == "Heron Body", r)
check("a column and a tab of his own are never checked", not any(r["column"] == "Heron notes" or r["tab"] == "Heron tab" for r in got["refused"]))
line = BG.line(r)
check("one cell, in a sentence", line == f'Styles, row {names["Heron Body"]} (Heron Body), Alignment: "Middle" was typed. It accepts Left, Centered, Right or Justified.', line)
said = BG.said(got["refused"], "The Global Standards workbook")
check("the notice counts the cells and names the first", said and said[0].startswith("The Global Standards workbook: 5 cells could not be used")
      and "Heron Body" in " ".join(said), said)
check("no cell, no notice", BG.said([], "The Global Standards workbook") == [])
wb2 = openpyxl.load_workbook(p)
check("the cell is never changed for him", wb2["Styles"].cell(names["Heron Body"], h.index("Alignment") + 1).value == "Middle")
res = SB.apply(c, [], got)
check("the reading is still taken: the rest of the workbook comes in", not res["problems"] and "Heron Body" in res["company"]["style_defs"], res["problems"])
hb = res["company"]["style_defs"]["Heron Body"]
check("a number it could not use is read as blank: not applied", "size" not in hb and hb.get("font") == "Arial", hb)
check("a word not on the list is kept as written (and never reaches Word)", hb.get("jc") == "Middle", hb)
check("a row whose Status is not a status waits as a Draft", "Heron Note" not in res["company"]["style_defs"]
      and res["company"]["book_meta"]["Styles"]["Heron Note"]["status"] == "Draft", res["company"]["book_meta"]["Styles"].get("Heron Note"))
# the app writes the workbook again: what was typed is still in the cells
SB.write(p, res["company"], res["recipes"], res["own_cols"], refused=got["refused"])
w3 = openpyxl.load_workbook(p)["Styles"]; h3 = [x.value for x in w3[1]]
n3 = {w3.cell(i, h3.index("Name") + 1).value: i for i in range(2, w3.max_row + 1)}
cell = lambda name, col: w3.cell(n3[name], h3.index(col) + 1).value            # noqa: E731
check("written again, each cell holds what was typed", (cell("Heron Body", "Alignment"), cell("Heron Body", "Size (pt)"), cell("Heron Note", "Bold"),
                                                         cell("Heron Note", "Status")) == ("Middle", 4000, "maybe", "Aproved"),
      (cell("Heron Body", "Alignment"), cell("Heron Body", "Size (pt)"), cell("Heron Note", "Bold"), cell("Heron Note", "Status")))
check("his own column is kept", cell("Heron Note", "Heron notes") == "anything at all")
again = SB.read(p)
check("read again, the same cells are listed", {(r["tab"], r["name"], r["column"]) for r in again["refused"]} == {(r["tab"], r["name"], r["column"]) for r in got["refused"]},
      again["refused"])
fixed = res["company"]; fixed["style_defs"]["Heron Body"]["size"] = 12       # the value set in the app since
SB.write(p, fixed, res["recipes"], res["own_cols"], refused=got["refused"])
w4 = openpyxl.load_workbook(p)["Styles"]
check("a value set in the app since is the one written", w4.cell(n3["Heron Body"], h3.index("Size (pt)") + 1).value == 12
      and w4.cell(n3["Heron Body"], h3.index("Alignment") + 1).value == "Middle")
by = BG.by_tab(got["refused"])
check("the cells by tab, for the page of that tab", sorted(by) == ["Page setups", "Styles"] and len(by["Styles"]) == 4, {k: len(v) for k, v in by.items()})
check("own columns are counted for the page", BG.own_count({"Styles": ["Heron notes", "Kestrel"], "Captions": []}, ("Styles",)) == 2)

# ------------------------------------------------------------------ the team library: read, said, kept
import teamlib as T
tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "Stationkeeper Data", "config"); os.makedirs(cfg)
S = {"team_library": ""}
data = PRL.load(cfg)
data["company"]["style_defs"] = {"Heron Body": {"type": "paragraph", "font": "Arial", "size": 11, "after": 6}}
PRL.save(cfg, data)
T.tick(cfg, S)
book = T.book_path(cfg, S)
wb = openpyxl.load_workbook(book); ws = wb["Styles"]; hh = [x.value for x in ws[1]]
ws.cell(2, hh.index("Size (pt)") + 1).value = "eleven"; ws.cell(2, hh.index("Space after (pt)") + 1).value = 8
wb.save(book)
res = T.tick(cfg, S)
check("the notice when the workbook is read names the cell", any('Styles, row 2 (Heron Body), Size (pt): "eleven" was typed' in x for x in res["said"]), res["said"])
check("the rest of the row came in", PRL.load(cfg)["company"]["style_defs"]["Heron Body"].get("after") == 8
      and "size" not in PRL.load(cfg)["company"]["style_defs"]["Heron Body"], PRL.load(cfg)["company"]["style_defs"])
glob, eff = T.refused(cfg)
check("the cells are kept for the standards pages", [(r["tab"], r["column"], r["typed"]) for r in glob] == [("Styles", "Size (pt)", "eleven")] and eff == [], glob)
d2 = PRL.load(cfg); d2["company"]["style_defs"]["Heron Body"]["before"] = 3; PRL.save(cfg, d2)     # a change in the app
T.tick(cfg, S)
ws = openpyxl.load_workbook(book)["Styles"]
check("the app wrote the workbook, and the cell still holds what he typed", ws.cell(2, hh.index("Space before (pt)") + 1).value == 3
      and ws.cell(2, hh.index("Size (pt)") + 1).value == "eleven", [x.value for x in ws[2]][:20])
wb = openpyxl.load_workbook(book); wb["Styles"].cell(2, hh.index("Size (pt)") + 1).value = 12; wb.save(book)
res = T.tick(cfg, S)
check("put right in Excel: nothing is listed any more", T.refused(cfg)[0] == [] and PRL.load(cfg)["company"]["style_defs"]["Heron Body"].get("size") == 12,
      (T.refused(cfg), res["said"]))

# every cell is kept, however many: a cell left off the list would be written back blank
many = {"sheets": {"Styles": [{"Name": f"Kestrel {i}", "Size (pt)": 4000 + i} for i in range(260)]},
        "headers": {"Styles": ["Name", "Size (pt)"]}, "rownos": {"Styles": list(range(2, 262))}}
got = BG.check(many)
rows = [{"Name": f"Kestrel {i}", "Size (pt)": None} for i in range(260)]
check("260 cells the tools cannot use: all 260 are listed and all are put back as typed", len(got) == 260
      and BG.put_back("Styles", rows, got) == 260 and rows[259]["Size (pt)"] == 4259, len(got))
print(f"BOOKGUARD 41750 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
