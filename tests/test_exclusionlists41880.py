"""4.188.0 (EL1, open item 160; claude/stationkeeper-acronyms-direction.md, "Exclusion Lists"; Nicholas 2026-12-14 17:49 MT:
"as easy as me deleting it from that list for it to return into a scan for a decision"). Exclusion Lists.xlsx beside
Global Standards: two tabs, read live; Terminology in any capitals, Acronyms, Abbreviations, Units as written; the
database's Exclude rows and the Left out always file carried over once; a deleted row comes back. Made-up terms only."""
import csv, json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "data")
import app_gui as A
import acrdb, acrskip as SK, exclusionlists as XL, teamlib

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


book = XL.path()
check("the workbook sits beside Global Standards.xlsx", os.path.dirname(book) == teamlib.folder(A.CONFIG_DIR)
      and os.path.basename(book) == "Exclusion Lists.xlsx", book)
check("no workbook yet: both tabs are empty", XL.read() == {XL.ACRONYMS: [], XL.TERMINOLOGY: [], XL.ONLY: []})   # 4.280.0: and Only as one meaning

# the database before 4.188.0: one row made only to exclude, one that had a meaning
os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
A.write_db_rows([["ZORBLE", "Acronym", "On the Exclusion List", "Exclude", {}],
                 ["KQV", "Acronym", "Kestrel Quality Vane", "Exclude", {"Excluded from": "Include"}],
                 ["KTX", "Acronym", "Kestrel Test Exchange", "Include", {}]])
inc, exc, up = A.load_database()
rows = XL.read()[XL.TERMINOLOGY]
check("the database's Exclude rows are carried to Terminology once", sorted(r["term"] for r in rows) == ["KQV", "ZORBLE"], rows)
check("... still excluded, in any capitals", "ZORBLE" in up and "KQV" in up and "KQV" not in inc, (sorted(up), sorted(inc)))
check("... carried once: noted on this PC", {"ZORBLE", "KQV"} <= XL.carried())
XL.remove(XL.TERMINOLOGY, ["kqv"])
inc, exc, up = A.load_database()
check("deleting its row (any capitals) brings it back, with the meaning it had", "KQV" not in up
      and inc.get("KQV", {}).get("definitions") == ["Kestrel Quality Vane"], inc.get("KQV"))
check("... and it is not carried again", [r["term"] for r in XL.read()[XL.TERMINOLOGY]] == ["ZORBLE"])

# typed straight into Excel with no app open: read live (4.233.0: ordinary words in Ordinary Words.xlsx)
import openpyxl
obook = XL.path(None, XL.TERMINOLOGY)
check("4.233.0: carried words go to Ordinary Words.xlsx beside it; no Exclusion Lists made for them",
      os.path.basename(obook) == "Ordinary Words.xlsx" and os.path.isfile(obook) and not os.path.isfile(book))
os.startfile = lambda *_a: None                    # D110: on Windows this left Excel open on it after every run
XL.open_in_excel()                                 # makes the Exclusion Lists (no Excel here)
wb = openpyxl.load_workbook(obook)
wb[XL.ORDINARY].append(["Warning", "", "", "a heading word", "By hand", "2026-12-15"])
time.sleep(0.05); wb.save(obook)
wb = openpyxl.load_workbook(book)
check("... a new Exclusion Lists has no Terminology tab", XL.TERMINOLOGY not in wb.sheetnames, wb.sheetnames)
wb[XL.ACRONYMS].append(["PoQ", "Pq", "", "", "By hand", "2026-12-15"])
time.sleep(0.05); wb.save(book)
inc, exc, up = A.load_database()
check("a row typed in Excel is read at the next read", "WARNING" in up and "Warning" in XL.read()[XL.TERMINOLOGY][-1]["term"])
check("Terminology matches in any capitals", acrdb.on_exclusion_list("WARNING") and acrdb.on_exclusion_list("warning"))
check("Acronyms, Abbreviations, Units matches as written, its forms and a final period", {"PoQ", "PoQ.", "Pq", "Pq."} <= SK.terms()
      and "POQ" not in SK.terms(), SK.terms())

# the scan
res = {"PoQ": {"status": "NEW CANDIDATE"}, "POQ": {"status": "NEW CANDIDATE"}}
SK.apply(res)
check("a scan leaves PoQ out of To decide but not POQ", SK.is_skipped(res["PoQ"]) and not SK.is_skipped(res["POQ"]), res)
SK.remove("PoQ")
SK.apply(res)
check("Take off deletes the row and PoQ is to decide again", not SK.is_skipped(res["PoQ"])
      and "PoQ" not in [r["term"] for r in XL.read()[XL.ACRONYMS]])
findings = {}
A.record_excluded(findings, "warning", "Kestrel SOW.docx (para 2)", exc)
check("a word found in other capitals is kept with where", findings["warning"]["excluded"]
      and findings["warning"]["locations"] == ["Kestrel SOW.docx (para 2)"], findings)

# writes go to the workbook, never the database
acrdb.exclusion_add([("Herewith", "Acronym", "not a term")])
check("Add to the Exclusion Lists goes on Terminology", acrdb.on_exclusion_list("HEREWITH")
      and not any(r[0] == "Herewith" for r in A.read_db_rows()))
check("... and is taken off there", XL.remove(XL.TERMINOLOGY, ["herewith"]) == 1 and not acrdb.on_exclusion_list("Herewith"))
SK.add("RE", "REVIEW")
check("a Part of a word rule stays in this PC's file", json.load(open(SK.path(), encoding="utf-8"))["skips"][0]["word"] == "REVIEW"
      and not XL.on_tab(XL.ACRONYMS, "RE"))

# a tab and a column of his own are kept
wb = openpyxl.load_workbook(obook)
wb.create_sheet("My notes").append(["keep me"])
wb[XL.ORDINARY].cell(row=1, column=7, value="Seen in")
wb.save(obook)
acrdb.exclusion_add([("Thereof", "", "")])
wb = openpyxl.load_workbook(obook)
check("a tab and a column of his own are kept when the app writes", "My notes" in wb.sheetnames
      and wb[XL.ORDINARY].cell(row=1, column=7).value == "Seen in", wb.sheetnames)
check("the Read me tabs say what each workbook is", wb[XL.README]["B1"].value == "Ordinary Words"
      and openpyxl.load_workbook(book)[XL.README]["B1"].value == "Exclusion Lists")


# what the review found
XL.add(XL.TERMINOLOGY, [{"term": "Am"}])
A.write_db_rows([["AM", "Acronym", "Kestrel Amplitude Mode", "Include", {}],
                 ["KACME", "Acronym", "a company", "Exclude", {"Excluded from": "Omit", "Omit reason": "Company or organization"}]])
inc, exc, up = A.load_database()
check("a database meaning in other capitals than the Terminology word stays (AM beside Am)", "AM" in inc, sorted(inc))
XL.remove(XL.TERMINOLOGY, ["KACME"])
inc, exc, up = A.load_database()
check("a carried row that was on the omit list comes back known, with its reason", inc.get("KACME", {}).get("known")
      and inc["KACME"].get("omit_reason") == "Company or organization", inc.get("KACME"))
XL.add(XL.TERMINOLOGY, [{"term": "contract"}])
inc, exc, up = A.load_database()
check("a word typed in small letters is matched by its capitals only, not as written in prose", "CONTRACT" in up and "contract" not in exc)
check("the carry record sits beside the workbook, for every PC that shares it", os.path.isfile(os.path.join(os.path.dirname(book), XL.CARRIED)))
os.remove(A.DB_FILE)
inc, exc, up = A.load_database()
check("with no database file the Terminology words still hold", "WARNING" in up)
bad = tempfile.mkdtemp()
open(XL.path(bad), "w").write("not a workbook")
open(XL.path(bad, XL.TERMINOLOGY), "w").write("not a workbook")   # 4.233.0: the carry's target
check("a half-synced workbook does not stop a carry from returning (the old rows hold)", XL.carry_database([("KQZ", "KQZ", "")], bad) == {"KQZ"}
      and SK.load(bad) == [])
two = tempfile.mkdtemp()
XL.add(XL.TERMINOLOGY, [{"term": "First"}], two)
real_save = XL._save
def racing(wb, p, was=None):                       # another PC writes between this PC's read and its write, once
    XL._save = real_save
    other = openpyxl.load_workbook(p); other[XL.ORDINARY].append(["Other PC"]); time.sleep(0.05); other.save(p)
    return real_save(wb, p, was)
XL._save = racing
XL.add(XL.TERMINOLOGY, [{"term": "Second"}], two)
check("a row another PC wrote meanwhile is kept: the add is made again on the new file",
      [r["term"] for r in XL.read(two)[XL.TERMINOLOGY]] == ["First", "Other PC", "Second"], XL.read(two))

A.write_db_rows([["KGVX", "Unit", "Kestrel Gauge", "Include", {}], ["KGVX", "Unit", "", "Exclude", {}]])
inc, exc, up = A.load_database()
check("an Exclude row its own database meaning always beat is not carried (it never left the term out)", "KGVX" in inc
      and not XL.on_tab(XL.TERMINOLOGY, "KGVX"))

# 4.233.0 (OW1): an Exclusion Lists made before keeps its Terminology rows until they move to Ordinary Words, once
old = tempfile.mkdtemp()
wb = XL._new_book()
ws = wb.create_sheet(XL.TERMINOLOGY); ws.append(list(XL.COLS)); ws.append(["Caution", "", "", "a label", "Kestrel", "2026-12-15"])
wb.save(XL.path(old))
check("an old Terminology row is still read before it moves", XL.on_tab(XL.TERMINOLOGY, "CAUTION", old))
check("... it moves to Ordinary Words once, the old tab taken out", XL.carry_ordinary(old) == 1 and XL.carry_ordinary(old) == 0
      and XL.TERMINOLOGY not in openpyxl.load_workbook(XL.path(old)).sheetnames
      and [r["term"] for r in XL.read(old)[XL.TERMINOLOGY]] == ["Caution"]
      and XL.read(old)[XL.TERMINOLOGY][0]["note"] == "a label")
wb = XL._new_book()
ws = wb.create_sheet(XL.TERMINOLOGY); ws.append(list(XL.COLS)); ws.append(["Notice"])
wb.save(XL.path(old))
check("taking a word off clears it from an old tab not moved yet too", XL.remove(XL.TERMINOLOGY, ["NOTICE"], old) == 1
      and not XL.on_tab(XL.TERMINOLOGY, "Notice", old))

n = sum(checks)
print(f"TEST EXCLUSIONLISTS 41880 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
