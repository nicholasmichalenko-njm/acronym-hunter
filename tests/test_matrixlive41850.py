"""4.185.0 (ER5, first release; claude/stationkeeper-the-record-and-the-app-direction.md, "The effort workbook"): the
matrix workbook is read live. A cell changed in Excel comes in; a row typed in Excel is a requirement typed by a
person; a row deleted in Excel is held until confirmed or put back; a person's own columns and rows without wording
are kept; a Decision or an Outline section the app does not know is listed, not used. Fictional data only."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import openpyxl
import compliance as C, matrixlive as ML

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def item(i, text, **k):
    it = {f: "" for f in C.FIELD.values()}
    it.update(id=i, text=text, decision="Keep", file="Kestrel RFP.pdf", loc="p. 3", section=i.rsplit("-", 1)[0], compound=False,
              key=C.text_key(text), page=3)
    it.pop("hlevel", None); it.pop("base", None); it.pop("cl", None)
    it.update(k)
    return it


def matrix(tag, n=4):
    d = os.path.join(tmp, tag); os.makedirs(d)
    M = C.Matrix(os.path.join(d, "Kestrel_Compliance_Matrix.xlsx"), "Kestrel")
    M.items = [item(f"L.{k}-01", f"The offeror shall deliver report {k}.") for k in range(1, n + 1)]
    M.outline = [{"num": "1", "title": "Approach", "level": 1}, {"num": "2", "title": "Staffing", "level": 1}]
    M.save()
    data = os.path.join(d, "appdata")
    ML.keep_base(data, M)
    return M, data


def edit(path, fn):
    wb = openpyxl.load_workbook(path)
    fn(wb)
    wb.properties.lastModifiedBy = "R. Diaz"                  # as Excel does when a person saves
    wb.save(path); wb.close()


def col(ws, name):
    return [c.value for c in ws[1]].index(name) + 1


def row_of(ws, i):
    return next(r for r in range(2, ws.max_row + 1) if ws.cell(row=r, column=1).value == i)


def read_in(M, data):
    T = ML.read(M.path)
    P = ML.plan(M, T, ML.load_base(data), T["by"], "2026-12-12 09:00")
    said = ML.apply(M, P) if ML.changes(P, M) else []
    ML.keep_read(data, T, P["ids"])
    return P, said


def by(M, i):
    return next((it for it in M.items if it["id"] == i), None)


# ------------------------------------------------------------------ nothing changed
M, data = matrix("same")
T = ML.read(M.path)
P = ML.plan(M, T, ML.load_base(data), "pat")
check("a workbook the app just wrote reads back with nothing to change", not ML.changes(P, M) and not P["bad"], {k: v for k, v in P.items() if v})
check("the copy to compare with is in the app data folder, with a format number",
      json.load(open(os.path.join(data, ML.BASE), encoding="utf-8"))["format"] == 1 and set(ML.load_base(data)["rows"]) == {it["id"] for it in M.items})
L = C.Matrix(M.path, "Kestrel").load()
check("the matrix loads as before", [it["id"] for it in L.items] == [it["id"] for it in M.items] and L.items[0]["text"] == M.items[0]["text"]
      and L.own == [] and L.loose == [])

# ------------------------------------------------------------------ a cell changed in Excel
M, data = matrix("cell")
def f(wb):
    ws = wb[ML.SHEET]
    ws.cell(row=row_of(ws, "L.2-01"), column=col(ws, "Notes")).value = "Ask the customer"
    ws.cell(row=row_of(ws, "L.3-01"), column=col(ws, "Decision")).value = "drop"
    ws.cell(row=row_of(ws, "L.1-01"), column=col(ws, "Outline section")).value = C.outline_label(M.outline[1])
    ws.cell(row=row_of(ws, "L.4-01"), column=col(ws, "Requirement")).value = "The offeror shall deliver report 4 each month."
edit(M.path, f)
by(M, "L.4-01")["status"] = "Drafted"                       # changed in the app since the last reading, another cell
P, said = read_in(M, data)
check("a note typed in Excel is in the matrix", by(M, "L.2-01")["notes"] == "Ask the customer")
check("a decision typed in lower case is taken as the decision", by(M, "L.3-01")["decision"] == "Drop")
check("an outline section picked in Excel places the row", by(M, "L.1-01")["map"] == C.outline_label(M.outline[1]))
check("wording changed in Excel is the row's wording", by(M, "L.4-01")["text"].endswith("each month."))
check("... and the cell changed in the app on the same row stands", by(M, "L.4-01")["status"] == "Drafted")
check("the person is told how many cells came in", said and "4 cells" in said[0], said)
M.save(); ML.keep_base(data, M)
P, said = read_in(M, data)
check("after the app writes, the next reading changes nothing", not ML.changes(P, M), {k: v for k, v in P.items() if v})

# changed in both places: the workbook's is kept, and that is said
M, data = matrix("both")
edit(M.path, lambda wb: setattr(wb[ML.SHEET].cell(row=2, column=col(wb[ML.SHEET], "Notes")), "value", "From Excel"))
M.items[0]["notes"] = "From the app"
P, said = read_in(M, data)
check("a cell changed here and in Excel keeps the workbook's", M.items[0]["notes"] == "From Excel" and P["both"] == [("L.1-01", "Notes")])
check("... and that is said", any("Changed here and in Excel" in s and "L.1-01" in s for s in said), said)

# changed in the app only: a reading of the older workbook does not undo it
M, data = matrix("mine")
M.items[1]["notes"] = "Typed in the app"
P, said = read_in(M, data)
check("a cell changed in the app only is not undone by reading the workbook", M.items[1]["notes"] == "Typed in the app" and not P["set"])

# ------------------------------------------------------------------ cells not used
M, data = matrix("bad")
def f(wb):
    ws = wb[ML.SHEET]
    ws.cell(row=2, column=col(ws, "Decision")).value = "Maybe"
    ws.cell(row=3, column=col(ws, "Outline section")).value = "9 Pricing"
edit(M.path, f)
P, said = read_in(M, data)
check("a Decision the app does not know is not used and is listed", M.items[0]["decision"] == "Keep" and any(b[1] == "Decision" and b[2] == "Maybe" for b in P["bad"]), P["bad"])
check("an Outline section that is not a heading of the outline is not used and is listed",
      M.items[1]["map"] == "" and any(b[1] == "Outline section" and b[2] == "9 Pricing" for b in P["bad"]), P["bad"])

# ------------------------------------------------------------------ a row typed in Excel
M, data = matrix("typed")
def f(wb):
    ws = wb[ML.SHEET]
    r = ws.max_row + 1
    ws.cell(row=r, column=col(ws, "Requirement")).value = "The offeror shall name a transition lead."
    ws.cell(row=r + 1, column=col(ws, "Requirement")).value = "The offeror shall hold a kickoff."
    ws.cell(row=r + 1, column=col(ws, "Decision")).value = "Context"
    ws.cell(row=r + 1, column=col(ws, "Outline section")).value = C.outline_label(M.outline[0])
    ws.cell(row=r + 2, column=col(ws, "ID")).value = "L.1-01"          # pasted with another row's ID
    ws.cell(row=r + 2, column=col(ws, "Requirement")).value = "The offeror shall brief monthly."
edit(M.path, f)
P, said = read_in(M, data)
new = [it for it in M.items if it["file"] == ML.TYPED]
check("a row typed under the last one is in the matrix with only its wording", len(M.items) == 7 and len(new) == 3, [it["id"] for it in M.items])
check("... as a requirement typed by a person: kept, no place in a customer document, and marked so",
      new[0]["decision"] == "Keep" and new[0]["loc"] == "typed in Excel by R. Diaz, 2026-12-12" and new[0]["page"] is None and not new[0]["place"], new[0])
check("... the app fills its ID", [it["id"] for it in new] == ["TYPED-01", "TYPED-02", "TYPED-03"], [it["id"] for it in new])
check("... a decision and an outline section typed with it are used", new[1]["decision"] == "Context" and new[1]["map"] == C.outline_label(M.outline[0]))
check("... a row pasted with another row's ID is a new row, and that row is untouched", by(M, "L.1-01")["text"].endswith("report 1."))
check("the person is told", any("3 rows typed in Excel" in s for s in said), said)
check("... and the workbook is to be written, to fill in the IDs", ML.to_write(P))
edit(M.path, lambda wb: setattr(wb[ML.SHEET].cell(row=2, column=col(wb[ML.SHEET], "Notes")), "value", "Saved again before the app wrote"))
P2, _s = read_in(M, data)
check("saved in Excel again before the app could write the IDs: the typed rows are not added twice",
      len(M.items) == 7 and not P2["add"] and not P2["hold"] and M.items[0]["notes"].startswith("Saved again"), [it["id"] for it in M.items])
M.save(); ML.keep_base(data, M)
L = C.Matrix(M.path, "Kestrel").load()
check("the typed rows are written back with their IDs and load again", [it["id"] for it in L.items][-3:] == ["TYPED-01", "TYPED-02", "TYPED-03"]
      and L.items[-3]["file"] == ML.TYPED)
P, said = read_in(M, data)
check("... and the next reading adds nothing", not ML.changes(P, M) and len(M.items) == 7)
edit(M.path, lambda wb: setattr(wb[ML.SHEET].cell(row=wb[ML.SHEET].max_row + 1, column=col(wb[ML.SHEET], "Requirement")), "value", "The offeror shall report risks."))
read_in(M, data)
check("a later typed row takes the next free ID", M.items[-1]["id"] == "TYPED-04", M.items[-1]["id"])

# ------------------------------------------------------------------ a row with no wording, a person's own column
M, data = matrix("loose")
def f(wb):
    ws = wb[ML.SHEET]
    n = ws.max_column + 1
    ws.cell(row=1, column=n).value = "Win theme"
    ws.cell(row=2, column=n).value = "Speed"
    r = ws.max_row + 1
    ws.cell(row=r, column=col(ws, "Notes")).value = "wording to come"
    ws.cell(row=r, column=col(ws, "Owner")).value = "Pat"
edit(M.path, f)
P, said = read_in(M, data)
check("a row with no wording is not a requirement, and is kept and listed", len(M.items) == 4 and M.loose == [{"Owner": "Pat", "Notes": "wording to come"}], M.loose)
check("a column of the person's own is kept with its row", M.own == ["Win theme"] and M.items[0]["own"] == {"Win theme": "Speed"} and "own" not in M.items[1])
M.save(); ML.keep_base(data, M)
wb = openpyxl.load_workbook(M.path); ws = wb[ML.SHEET]
check("both are written back: the column after the app's, the row at the foot as typed",
      ws.cell(row=1, column=len(C.COLUMNS) + 1).value == "Win theme" and ws.cell(row=2, column=len(C.COLUMNS) + 1).value == "Speed"
      and ws.cell(row=6, column=col(ws, "Notes")).value == "wording to come" and ws.cell(row=6, column=col(ws, "Owner")).value == "Pat")
wb.close()
L = C.Matrix(M.path, "Kestrel").load()
check("... and a later opening has them", L.own == ["Win theme"] and L.items[0]["own"] == {"Win theme": "Speed"} and L.loose == M.loose)
P, said = read_in(M, data)
check("... and the next reading changes nothing", not ML.changes(P, M), {k: v for k, v in P.items() if v})
def f(wb):
    ws = wb[ML.SHEET]
    ws.cell(row=6, column=col(ws, "Requirement")).value = "The offeror shall staff a help desk."
    ws.cell(row=2, column=len(C.COLUMNS) + 1).value = None
edit(M.path, f)
P, said = read_in(M, data)
check("wording typed on a kept row makes it a requirement", len(M.items) == 5 and M.items[-1]["notes"] == "wording to come" and M.loose == [])
check("a cell of the person's own emptied in Excel is emptied", "own" not in M.items[0])

# ------------------------------------------------------------------ a row deleted in Excel is held
M, data = matrix("held")
M.setup = None
edit(M.path, lambda wb: wb[ML.SHEET].delete_rows(row_of(wb[ML.SHEET], "L.2-01")))
P, said = read_in(M, data)
h = by(M, "L.2-01")
check("a row deleted in Excel stays in the matrix, held", len(M.items) == 4 and h and h["held"] == {"when": "2026-12-12 09:00", "who": "R. Diaz", "after": "L.1-01"}, h and h.get("held"))
check("... the person is told that nothing is left out until confirmed", any("removed in Excel" in s and "until you confirm" in s for s in said), said)
check("... it is listed as waiting", ML.held(M) == [("L.2-01", "L.2", "The offeror shall deliver report 2.", "2026-12-12 09:00", "R. Diaz")], ML.held(M))
check("... it still counts: kept requirements are still four", M.counts()["Keep"] == 4)
M.save(); ML.keep_base(data, M)
wb = openpyxl.load_workbook(M.path)
ids = [r[0] for r in wb[ML.SHEET].iter_rows(min_row=2, values_only=True)]
hs = [list(r) for r in wb[ML.HELD_SHEET].iter_rows(values_only=True)]
wb.close()
check("the workbook keeps it on the Removed in Excel tab, with who and when, not on the matrix tab",
      "L.2-01" not in ids and hs[0][:4] == ML.HELD_COLS + ["ID"] and hs[1][:4] == ["2026-12-12 09:00", "R. Diaz", "L.1-01", "L.2-01"], hs[:2])
L = C.Matrix(M.path, "Kestrel").load()
check("a later opening, or another PC, has the row held in its place", [it["id"] for it in L.items] == ["L.1-01", "L.2-01", "L.3-01", "L.4-01"]
      and L.items[1]["held"]["who"] == "R. Diaz" and L.items[1]["text"].endswith("report 2."))
P, said = read_in(M, data)
check("the next reading does not hold it twice or drop it", not ML.changes(P, M) and by(M, "L.2-01")["held"]["when"] == "2026-12-12 09:00", {k: v for k, v in P.items() if v})
# another PC that has not read the hold yet
M2 = C.Matrix(M.path, "Kestrel"); M2.items = [item(f"L.{k}-01", f"The offeror shall deliver report {k}.") for k in range(1, 5)]; M2.outline = list(M.outline)
d2 = os.path.join(tmp, "held", "pc2"); ML._save_base(d2, {it["id"]: ML.cells(M2, it) for it in M2.items}, [])
P2, _s = read_in(M2, d2)
check("another PC reading the workbook holds the row too, with the first PC's who and when",
      by(M2, "L.2-01")["held"] == {"when": "2026-12-12 09:00", "who": "R. Diaz", "after": "L.1-01"} and not P2["hold"])
# put back in the app
check("Put back: the row is on the matrix tab again", ML.put_back(M, ["L.2-01"]) == 1 and "held" not in by(M, "L.2-01"))
M.save(); ML.keep_base(data, M)
wb = openpyxl.load_workbook(M.path)
check("... and the Removed in Excel tab is gone when nothing waits", ML.HELD_SHEET not in wb.sheetnames
      and [r[0] for r in wb[ML.SHEET].iter_rows(min_row=2, values_only=True)] == ["L.1-01", "L.2-01", "L.3-01", "L.4-01"])
wb.close()
P2, _s = read_in(M2, d2)
check("... and the other PC puts it back at its next reading", "held" not in by(M2, "L.2-01") and P2["back"] == ["L.2-01"])
# confirm in the app
edit(M.path, lambda wb: wb[ML.SHEET].delete_rows(row_of(wb[ML.SHEET], "L.3-01")))
read_in(M, data)
check("Confirm: the row leaves the matrix", by(M, "L.3-01")["held"] and ML.confirm(M, ["L.3-01"]) == 1 and by(M, "L.3-01") is None and len(M.items) == 3)
M.save(); ML.keep_base(data, M)
P2, s2 = read_in(M2, d2)
check("... and it is out of the matrix on the other PC at its next reading: confirmed once is confirmed",
      by(M2, "L.3-01") is None and P2["drop"] == ["L.3-01"] and any("out of the matrix" in x for x in s2), s2)
# confirmed in the workbook: taken off the Removed in Excel tab too
M, data = matrix("held2")
edit(M.path, lambda wb: wb[ML.SHEET].delete_rows(2))
read_in(M, data); M.save(); ML.keep_base(data, M)
edit(M.path, lambda wb: wb[ML.HELD_SHEET].delete_rows(2))
P, said = read_in(M, data)
check("a row taken off the Removed in Excel tab as well is confirmed there", by(M, "L.1-01") is None and P["gone"] == ["L.1-01"] and any("confirmed in the workbook" in s for s in said), said)
# deleted in Excel while the app was closed
M, data = matrix("closed")
edit(M.path, lambda wb: (wb[ML.SHEET].delete_rows(row_of(wb[ML.SHEET], "L.3-01")), wb[ML.SHEET].delete_rows(2)))
L = C.Matrix(M.path, "Kestrel").load()
base = ML.load_base(data); ML.keep_base(data, L)
check("a row deleted in Excel while the app was closed is held when the effort opens", L.saved_by == "R. Diaz" and ML.opened(L, base, "2026-12-12 09:00") == 2
      and [it["id"] for it in L.items] == ["L.1-01", "L.2-01", "L.3-01", "L.4-01"] and L.items[0]["held"] == {"when": "2026-12-12 09:00", "who": "R. Diaz", "after": "(first)"}
      and L.items[2]["held"]["after"] == "L.2-01" and L.items[2]["text"].endswith("report 3."), [(it["id"], it.get("held")) for it in L.items])
P, said = read_in(L, data)
check("... and a reading before the app wrote keeps it held", len(ML.held(L)) == 2 and not ML.changes(P, L), {k: v for k, v in P.items() if v})
M, data = matrix("closed2")
del M.items[1]; M.save()
L = C.Matrix(M.path, "Kestrel").load()
check("a row the app removed on another PC is not held here: the app wrote the workbook last", L.saved_by == ML.APP and ML.opened(L, ML.load_base(data)) == 0 and len(L.items) == 3)
check("with no agreed reading, opening holds nothing", ML.opened(L, None) == 0)
# pasted back on the matrix tab
M, data = matrix("held3")
keep = {}
def f(wb):
    ws = wb[ML.SHEET]
    keep["row"] = [c.value for c in ws[3]]
    ws.delete_rows(3)
edit(M.path, f)
read_in(M, data); M.save(); ML.keep_base(data, M)
edit(M.path, lambda wb: wb[ML.SHEET].append(keep["row"]))
P, said = read_in(M, data)
check("a held row pasted back on the matrix tab is put back", "held" not in by(M, "L.2-01") and any("back in the matrix" in s for s in said), said)
# the first held row
M, data = matrix("held4")
edit(M.path, lambda wb: wb[ML.SHEET].delete_rows(2))
read_in(M, data); M.save()
L = C.Matrix(M.path, "Kestrel").load()
check("the first row, held, loads first again", [it["id"] for it in L.items][0] == "L.1-01" and L.items[0]["held"]["after"] == "(first)")

# ------------------------------------------------------------------ a row the app took out, and no agreed reading
M, data = matrix("appdel")
del M.items[1]
P, said = read_in(M, data)
check("a row removed in the app is not brought back by reading the older workbook", len(M.items) == 3 and not P["add"] and not P["keep"])
M, data = matrix("appdel2")
del M.items[1]
edit(M.path, lambda wb: setattr(wb[ML.SHEET].cell(row=3, column=col(wb[ML.SHEET], "Notes")), "value", "Still needed"))
P, said = read_in(M, data)
check("... unless someone changed it in Excel meanwhile: then it is kept, and that is said",
      len(M.items) == 4 and by(M, "L.2-01")["notes"] == "Still needed" and any("taken out here and changed in Excel" in s for s in said), said)
M, data = matrix("nobase")
os.remove(os.path.join(data, ML.BASE))
edit(M.path, lambda wb: (wb[ML.SHEET].delete_rows(2), setattr(wb[ML.SHEET].cell(row=2, column=col(wb[ML.SHEET], "Notes")), "value", "New note")))
T = ML.read(M.path); P = ML.plan(M, T, ML.load_base(data), "pat")
ML.apply(M, P)
check("with no agreed reading yet: a changed cell comes in, a missing row is neither held nor dropped",
      by(M, "L.2-01")["notes"] == "New note" and len(M.items) == 4 and not ML.held(M))

# ------------------------------------------------------------------ the pieces
check("an empty row is nothing; a cell is read without outer spaces or control characters",
      ML.parse_row([None, ""], {"ID": 0, "Requirement": 1}) is None and ML.norm("  a\x0bb  ") == C.clean_chars("a\x0bb").strip())
import formats as FM
check("the kept reading has a format number", ML.FORMAT == FM.number("matrix base") == 1)
print(f"{sum(checks)} of {len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
