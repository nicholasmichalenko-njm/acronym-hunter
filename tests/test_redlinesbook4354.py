"""4.354.0 (RL-A): the Effort Redlines workbook: the 23 agreed columns, rows kept by their hidden ID, what a person did
in Excel kept, and words that look like a formula kept as words."""
import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import openpyxl
import redlinesbook as RB
import workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


d = tempfile.mkdtemp()
p = RB.path_of(os.path.join(d, "Kestrel_Effort_List.xlsx"), "Kestrel")
check("it is named for the effort, beside its other workbooks", p == os.path.join(d, "Kestrel Effort Redlines.xlsx"), p)
check("no workbook yet reads as no rows", RB.read(p) == [])
row = {"ID": "RL1-1", "Document": "SOW", "Version": 1, "Place": "Page 2, 3.1 Reports", "Mark": "Replace", "Came from": "Marked on the page",
       "Customer's words": "five (5)", "Our words": "=ten", "State": "Answered", "Made by": "Avery Cole", "Made on": "2026-12-26 23:10"}
RB.write(p, "Kestrel", put=[row], made_by="Stationkeeper 4.354.0", who="Avery Cole")
wb = openpyxl.load_workbook(p)
check("Read me first, then Redlines", wb.sheetnames == ["Read me", "Redlines"], wb.sheetnames)
rm = {r[0].value: r[1].value for r in wb["Read me"].iter_rows(max_col=2) if r[0].value}
check("the Read me says what it is and whose", rm.get("This workbook is") == "Effort Redlines" and rm.get("It belongs to") == "Kestrel" and rm.get("Format") == 1, rm)
ws = wb["Redlines"]
check("the 23 agreed columns, in their order", [c.value for c in ws[1]] == ["ID", "Document", "Version", "Replaced", "Place", "Mark", "Came from",
      "Customer's words", "Our words", "What was asked", "Who answers", "Answer", "Reason for the customer", "Team note", "State", "Agreed by", "Agreed on",
      "After the customer's new version", "Customer's version looked at", "Outcome", "Made by", "Made on", "Changed"], [c.value for c in ws[1]])
check("the ID column is hidden", ws.column_dimensions["A"].hidden)
dv = {str(v.sqref).split("2")[0]: v.formula1 for v in ws.data_validations.dataValidation}
check("each choice column has its drop-down", dv.get("F") == '"Strike,Insert,Replace,Comment"' and dv.get("O") == '"Needs an Answer,Answered,Agreed"'
      and set(dv) == {"D", "F", "G", "L", "O", "R", "T"}, dv)
check("words that look like a formula stay words", ws["I2"].value == "=ten" and ws["I2"].data_type == "s", ws["I2"].data_type)
check("Changed says who and when", str(ws["W2"].value).startswith("Avery Cole 20"), ws["W2"].value)
got = RB.read(p)
check("it reads back as written", len(got) == 1 and all(got[0][k] == v for k, v in row.items()), got)

# a person works in Excel
ws["K2"] = "Rowan Hale"
ws.move_range("H1:H2", cols=17)                       # their own order: Customer's words at the far right
ws["H1"] = "My column"; ws["H2"] = "keep me"
wb.create_sheet("My tab")["A1"] = "mine"
wb.save(p)
RB.write(p, "Kestrel", put=[{"ID": "RL1-1", "Our words": "twelve"}, {"ID": "RL1-2", "Mark": "Strike", "Customer's words": "x\x07y"}], who="Avery Cole")
got = RB.read(p)
check("only what changed is written", (got[0]["Our words"], got[0]["Who answers"], got[0]["Customer's words"]) == ("twelve", "Rowan Hale", "five (5)"), got[0])
check("a new row goes under the last", [r["ID"] for r in got] == ["RL1-1", "RL1-2"])
check("a letter Excel cannot hold is left out", got[1]["Customer's words"] == "xy", got[1])
wb = openpyxl.load_workbook(p)
check("their column and their tab are kept", wb["Redlines"]["H2"].value == "keep me" and "My tab" in wb.sheetnames)
check("words like a formula are still words after another save", RB.write(p, "Kestrel", put=[{"ID": "RL1-2", "Our words": "=1+1"}]) is None and
      RB.write(p, "Kestrel", put=[{"ID": "RL1-1", "Team note": "n"}]) is None and RB.read(p)[1]["Our words"] == "=1+1", RB.read(p))
RB.write(p, "Kestrel", drop=["RL1-1"])
check("a row taken out is gone", [r["ID"] for r in RB.read(p)] == ["RL1-2"])

# open in Excel
real = W.replace_retry


def held(*_a, **_k):
    raise PermissionError(13, "in use", p)


W.replace_retry = held
try:
    RB.write(p, "Kestrel", put=[{"ID": "RL1-3", "Mark": "Strike"}])
    said = False
except RB.Locked:
    said = True
finally:
    W.replace_retry = real
check("open in Excel: it says so, and leaves nothing behind", said and [r["ID"] for r in RB.read(p)] == ["RL1-2"] and
      sorted(os.listdir(d)) == ["Kestrel Effort Redlines.xlsx"], os.listdir(d))
wb = openpyxl.load_workbook(p)
for r in wb["Read me"].iter_rows(max_col=2):
    if r[0].value == "Format":
        r[1].value = 9
wb.save(p)
try:
    RB.write(p, "Kestrel", put=[{"ID": "x"}]); newer = False
except RB.Newer:
    newer = True
check("a newer version's workbook is read and never written", newer and len(RB.read(p)) == 1)
q = os.path.join(d, "other.xlsx")
wb["Read me"]["B1"] = "Effort Standards"; wb.save(q)
check("a workbook that says it is another kind is not read as this one", RB.read(q) == [])

ok = all(checks)
print(f"REDLINESBOOK4354 {'OK' if ok else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if ok else 1)
