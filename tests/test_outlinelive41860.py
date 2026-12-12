"""4.186.0 (ER5, second release; claude/stationkeeper-the-record-and-the-app-direction.md, "The effort workbook"): the
Outline tab of the matrix workbook in plain columns (Number, Title, Required by, Author, Due, Pages, Direction), read
live. What is typed there is what Setup reads; a title typed in an empty row is a new heading; a retitled heading keeps
what is placed in it; a heading deleted in Excel is held; the first eight columns stay where earlier versions read
them. Fictional data only."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import openpyxl
import compliance as C, matrixlive as ML, outlinelive as OL, setupdoc as SD, outline_ops as O

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def matrix(tag):
    d = os.path.join(tmp, tag); os.makedirs(d)
    M = C.Matrix(os.path.join(d, "Kestrel_Compliance_Matrix.xlsx"), "Kestrel")
    M.outline = [{"num": "1", "title": "Approach", "level": 1, "auto": True}, {"num": "1.1", "title": "Method", "level": 2, "auto": True},
                 {"num": "2", "title": "Staffing", "level": 1, "auto": True}, {"num": "3", "title": "Risk", "level": 1, "auto": True}]
    it = {f: "" for f in C.FIELD.values()}
    it.update(id="L.1-01", text="The offeror shall describe its method.", decision="Keep", file="Kestrel RFP.pdf", loc="p. 3", section="L.1",
              compound=False, key="k1", page=3, map="1.1 Method")
    for k in ("hlevel", "base", "cl"):
        it.pop(k)
    M.items = [it]
    SD.setup_of(M)
    SD.set_people(M, "2 Staffing", "Pat Lee", "")
    M.outline[2]["limit"] = 5
    M.save()
    data = os.path.join(d, "appdata")
    ML.keep_base(data, M)
    return M, data


def edit(path, fn, by="R. Diaz"):
    wb = openpyxl.load_workbook(path)
    fn(wb[OL.SHEET])
    wb.properties.lastModifiedBy = by
    wb.save(path); wb.close()


def col(ws, name):
    return [c.value for c in ws[1]].index(name) + 1


def row_of(ws, title):
    return next(r for r in range(2, ws.max_row + 1) if ws.cell(row=r, column=2).value == title)


def read_in(M, data):
    T = ML.read(M.path)
    base = ML.load_base(data)
    PO = OL.plan(M, T["outline"], (base or {}).get("outline"), T["by"], T["by"] == ML.APP, "2026-12-12 09:00")
    said = OL.apply(M, PO) if OL.changes(PO, M) else []
    P = ML.plan(M, T, base, T["by"], "2026-12-12 09:00")
    if ML.changes(P, M):
        said += ML.apply(M, P)
    ML.keep_read(data, T, P["ids"], PO["oids"])
    return PO, said


def head(M, title):
    return next((o for o in M.outline if o["title"] == title), None)


# ------------------------------------------------------------------ the tab as written
M, data = matrix("tab")
wb = openpyxl.load_workbook(M.path); ws = wb[OL.SHEET]
hd = [c.value for c in ws[1]]
check("the first eight columns are where every earlier version reads them", hd[:8] == ["Number", "Title", "Level", "Keep and Context rows placed", "Numbering",
      "From RFP section", "Part", "Builder"])
check("then the plain columns a person fills in, and the note for a removed heading", hd[8:] == ["Required by", "Author", "Due", "Pages", "Direction", "Removed in Excel"])
check("the app's own columns are hidden, the ones a person reads are not",
      all(ws.column_dimensions[openpyxl.utils.get_column_letter(col(ws, h))].hidden for h in OL.HIDDEN)
      and not any(ws.column_dimensions[openpyxl.utils.get_column_letter(col(ws, h))].hidden for h in ["Number", "Title", "Level", "Part"] + OL.PLAIN))
r = row_of(ws, "Staffing")
check("a heading's author and page limit are in its row", ws.cell(row=r, column=col(ws, "Author")).value == "Pat Lee" and str(ws.cell(row=r, column=col(ws, "Pages")).value) == "5")
check("each heading carries an ID in the builder's data", all(json.loads(ws.cell(row=k, column=8).value)["oid"].startswith("H") for k in range(2, 6)))
check("the rows placed are still counted", ws.cell(row=row_of(ws, "Method"), column=4).value == 1)
wb.close()
L = C.Matrix(M.path, "Kestrel").load()
check("the outline loads as before, with the same IDs", [(o["num"], o["title"], o["level"], o.get("auto")) for o in L.outline] == [(o["num"], o["title"], o["level"], o.get("auto")) for o in M.outline]
      and [o["oid"] for o in L.outline] == [o["oid"] for o in M.outline] and L.outline[2]["limit"] == 5 and not L.outline_ids_new)
PO, said = read_in(M, data)
check("a workbook the app just wrote reads back with nothing to change", not OL.changes(PO, M) and not PO["bad"] and not said, PO)

N = C.Matrix(os.path.join(tmp, "nosetup.xlsx"), "Kestrel"); N.outline = [{"num": "1", "title": "Approach", "level": 1}]; N.save()
check("writing a matrix that has no setup yet gives it none", N.setup is None and "Setup data" not in openpyxl.load_workbook(N.path, read_only=True).sheetnames)
# ------------------------------------------------------------------ cells typed in Excel are what Setup reads
def f(ws):
    r = row_of(ws, "Risk")
    ws.cell(row=r, column=col(ws, "Author")).value = "Sam Ortiz"
    ws.cell(row=r, column=col(ws, "Due")).value = __import__("datetime").datetime(2027, 1, 15)
    ws.cell(row=r, column=col(ws, "Pages")).value = 3
    ws.cell(row=r, column=col(ws, "Direction")).value = "Lead with the two top risks."
    ws.cell(row=r, column=col(ws, "Required by")).value = "L.4.3"
    ws.cell(row=row_of(ws, "Staffing"), column=col(ws, "Pages")).value = "five"
edit(M.path, f)
PO, said = read_in(M, data)
S = SD.setup_of(M)
check("an author typed in Excel is the section's lead", SD.section_people(M, "3 Risk")["lead"] == "Sam Ortiz")
check("a due date typed as a date is the section's due date", S["due"]["3 Risk"] == "2027-01-15")
check("pages, direction and required by are the heading's", head(M, "Risk")["limit"] == 3 and S["mgmt"]["3 Risk"] == "Lead with the two top risks." and head(M, "Risk")["ref"] == "L.4.3")
check("a Pages cell that is not a whole number is not used and is listed", head(M, "Staffing")["limit"] == 5 and any(b[1] == "Pages" and b[2] == "five" for b in PO["bad"]), PO["bad"])
check("the person is told", said and "5 cells changed in Excel" in said[0], said)
M.save(); ML.keep_base(data, M)
PO, said = read_in(M, data)
check("after the app writes, the next reading changes nothing", not OL.changes(PO, M), PO)

# changed in both, and changed in the app only
M, data = matrix("both")
edit(M.path, lambda ws: setattr(ws.cell(row=row_of(ws, "Staffing"), column=col(ws, "Author")), "value", "Kim Park"))
SD.set_people(M, "2 Staffing", "Lee Wong", "")
SD.setup_of(M)["mgmt"]["3 Risk"] = "Typed in the app"
PO, said = read_in(M, data)
check("an author changed here and in Excel keeps the workbook's, and that is said", SD.section_people(M, "2 Staffing")["lead"] == "Kim Park"
      and any("Changed here and in Excel" in s for s in said), said)
check("direction typed in the app only is not undone by reading the workbook", SD.setup_of(M)["mgmt"]["3 Risk"] == "Typed in the app")

# ------------------------------------------------------------------ a retitled heading, a number changed
M, data = matrix("title")
def f(ws):
    ws.cell(row=row_of(ws, "Method"), column=2).value = "Technical method"
    ws.cell(row=row_of(ws, "Staffing"), column=1).value = "7"
    ws.cell(row=row_of(ws, "Risk"), column=2).value = None
edit(M.path, f)
PO, said = read_in(M, data)
check("a heading retitled in Excel keeps what is placed in it", head(M, "Technical method") is not None and M.items[0]["map"] == "1.1 Technical method")
check("a number changed in Excel is not used and is listed: a heading is numbered by its place",
      head(M, "Staffing")["num"] == "2" and any(b[1] == "Number" and b[2] == "7" for b in PO["bad"]), PO["bad"])
check("a title emptied in Excel is not used and is listed", head(M, "Risk") is not None and any(b[1] == "Title" for b in PO["bad"]), PO["bad"])
check("... and the workbook is to be written, so the cells go back", OL.to_write(PO))

# ------------------------------------------------------------------ a heading typed in Excel
M, data = matrix("typed")
def f(ws):
    ws.insert_rows(4)                                      # after 1.1 Method
    ws.cell(row=4, column=2).value = "Tools"
    ws.cell(row=4, column=3).value = 2
    r = ws.max_row + 1
    ws.cell(row=r, column=2).value = "Past performance"
    ws.cell(row=r, column=col(ws, "Author")).value = "Dee Novak"
    ws.cell(row=r + 1, column=col(ws, "Direction")).value = "to come"
edit(M.path, f)
PO, said = read_in(M, data)
check("a title typed in a row is a new heading, after the heading above it and numbered by its place",
      [C.outline_label(o) for o in M.outline] == ["1 Approach", "1.1 Method", "1.2 Tools", "2 Staffing", "3 Risk", "4 Past performance"], [C.outline_label(o) for o in M.outline])
check("... what was typed with it is its own", SD.section_people(M, "4 Past performance")["lead"] == "Dee Novak")
check("... the person is told", any("2 headings typed in Excel" in s for s in said), said)
check("a row with cells and no title is kept and listed", M.outline_loose == [{"Direction": "to come"}], M.outline_loose)
edit(M.path, lambda ws: setattr(ws.cell(row=2, column=col(ws, "Due")), "value", "2027-02-01"))
PO, said = read_in(M, data)
check("saved in Excel again before the app wrote the IDs: the headings are not added twice", len(M.outline) == 6 and not PO["add"] and not PO["hold"], PO)
M.save(); ML.keep_base(data, M)
L = C.Matrix(M.path, "Kestrel").load()
check("written back and loaded again: the headings, and the row with no title at the foot", [C.outline_label(o) for o in L.outline] == [C.outline_label(o) for o in M.outline]
      and L.outline_loose == [{"Direction": "to come"}])
PO, said = read_in(M, data)
check("... and the next reading changes nothing", not OL.changes(PO, M), PO)
M, data = matrix("deeper")
def f(ws):
    r = ws.max_row + 1
    ws.cell(row=r, column=2).value = "Risk register"; ws.cell(row=r, column=3).value = 2
edit(M.path, f)
read_in(M, data)
check("a heading typed one level deeper goes under the heading above it", C.outline_label(M.outline[-1]) == "3.1 Risk register" and M.outline[-1]["level"] == 2, C.outline_label(M.outline[-1]))

# ------------------------------------------------------------------ a heading deleted in Excel is held
M, data = matrix("held")
edit(M.path, lambda ws: ws.delete_rows(row_of(ws, "Method")))
PO, said = read_in(M, data)
h = head(M, "Method")
check("a heading deleted in Excel stays in the outline, held, with its rows still placed", len(M.outline) == 4 and h.get("held", "").startswith("Removed 2026-12-12 09:00 by R. Diaz.")
      and M.items[0]["map"] == "1.1 Method", h)
check("... the person is told nothing is left out", any("removed in Excel" in s and "until you confirm" in s for s in said), said)
check("... it is listed as waiting", [x[1] for x in OL.held(M)] == ["1.1 Method"])
M.save(); ML.keep_base(data, M)
wb = openpyxl.load_workbook(M.path); ws = wb[OL.SHEET]
check("the workbook has the row back with a note in Removed in Excel", str(ws.cell(row=row_of(ws, "Method"), column=col(ws, OL.HELD)).value).startswith("Removed 2026-12-12 09:00 by R. Diaz."))
wb.close()
L = C.Matrix(M.path, "Kestrel").load()
check("a later opening, or another PC, has it held", head(L, "Method").get("held", "").startswith("Removed 2026"))
PO, said = read_in(M, data)
check("the next reading changes nothing", not OL.changes(PO, M), PO)
edit(M.path, lambda ws: ws.delete_rows(row_of(ws, "Method")))
PO, said = read_in(M, data)
check("deleted again in Excel: it still waits", head(M, "Method").get("held") and len(M.outline) == 4)
M.save(); ML.keep_base(data, M)
edit(M.path, lambda ws: setattr(ws.cell(row=row_of(ws, "Method"), column=col(ws, OL.HELD)), "value", None))
PO, said = read_in(M, data)
check("clearing the note in Excel puts the heading back", "held" not in head(M, "Method") and any("back in the outline" in s for s in said), said)
edit(M.path, lambda ws: ws.delete_rows(row_of(ws, "Method")))
read_in(M, data)
oid = head(M, "Method")["oid"]
check("Put back in the app", OL.put_back(M, [oid]) == 1 and "held" not in head(M, "Method"))
head(M, "Method")["held"] = "Removed"
check("Confirm in the app: the heading goes as Delete does, its rows to the heading above it", OL.confirm(M, [oid]) == 1 and head(M, "Method") is None
      and M.items[0]["map"] == "1 Approach" and [C.outline_label(o) for o in M.outline] == ["1 Approach", "2 Staffing", "3 Risk"])
M.save(); ML.keep_base(data, M)
# another PC
M2, d2 = matrix("pc2")
M2.path = M.path
for a, b in zip(M2.outline, C.Matrix(M.path, "Kestrel").load().outline[:1] + [{"oid": oid}] + C.Matrix(M.path, "Kestrel").load().outline[1:]):
    a["oid"] = b["oid"]
ML.keep_base(d2, M2)
PO, said = read_in(M2, d2)
check("a heading removed or confirmed on another PC goes here without a hold", head(M2, "Method") is None and PO["drop"] == [oid] and any("another PC" in s for s in said), said)

# ------------------------------------------------------------------ a workbook from before this version
M, data = matrix("old")
def f(ws):
    ws.delete_cols(9, 6)
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=8).value = None
wb = openpyxl.load_workbook(M.path); f(wb[OL.SHEET]); wb.save(M.path); wb.close()
L = C.Matrix(M.path, "Kestrel").load()
check("a workbook from before this version loads: the headings get IDs, to be written soon", len(L.outline) == 4 and L.outline_ids_new and all(o["oid"] for o in L.outline))
check("... its author and page limit are not cleared by the missing columns", SD.section_people(L, "2 Staffing")["lead"] == "Pat Lee")
ML.keep_base(data, L)
edit(M.path, lambda ws: setattr(ws.cell(row=row_of(ws, "Risk"), column=2), "value", "Risk and mitigation"))
PO, said = read_in(L, data)
check("... and a reading before the IDs are written knows each heading by its number: retitled, nothing added or held",
      [C.outline_label(o) for o in L.outline] == ["1 Approach", "1.1 Method", "2 Staffing", "3 Risk and mitigation"] and not PO["hold"] and not PO["add"],
      (PO, [C.outline_label(o) for o in L.outline]))
check("the base's outline is kept with the matrix base", set(ML.load_base(data)["outline"]) and ML.FORMAT == 1)
print(f"{sum(checks)} of {len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
