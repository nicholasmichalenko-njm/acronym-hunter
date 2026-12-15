"""4.189.0 (EL2, open item 160; his card EX5, 2026-12-14 18:02 MT: "One button, effort or every effort"; his words 18:01 MT:
"I may want to add just certain things to the exclusion list for the effort, and I may want to move them to the global
later"). The effort's own exclusion list is the Exclusion List tab of its workbook, matched as the shared lists are; a
scan leaves its terms out of To decide in this effort only; a draft check sends back none of either list; the tab is
worked out from the term. Made-up terms only."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "data")
import app_gui as A  # noqa: F401
import acrskip as SK, exclusionlists as XL
import openpyxl

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


tmp = tempfile.mkdtemp()
L = type("L", (), {"path": os.path.join(tmp, "Kestrel_Effort_List.xlsx"), "name": "Kestrel"})()
S = type("S", (), {"effort": L})()
book = XL.effort_book(S)
check("the effort's list is in its own workbook", os.path.basename(book.path) == "Kestrel_Effort_Record.xlsx", book.path)
try:
    XL.add(XL.ACRONYMS, [{"term": "KQw"}], book)
    check("no effort workbook yet: nothing is made in its place", False)
except FileNotFoundError:
    check("no effort workbook yet: nothing is made in its place", not os.path.exists(book.path))
wb = openpyxl.Workbook(); wb.active.title = "Read me"; wb.active.append(["This workbook is", "Effort Record"]); wb.save(book.path)

check("a row goes on its Exclusion List tab, with its list", XL.add(XL.ACRONYMS, [{"term": "KQw", "forms": ["Kqw"], "meaning": "Kestrel Quick Wing"}], book) == 1
      and XL.add(XL.TERMINOLOGY, [{"term": "Herein"}], book) == 1)
wb = openpyxl.load_workbook(book.path)
ws = wb[XL.EffortBook.SHEET]
check("... one tab, its List column saying which", [c.value for c in ws[1]][:3] == ["Term", "List", "Other forms"]
      and [r[1] for r in ws.iter_rows(min_row=2, values_only=True)] == [XL.ACRONYMS, XL.TERMINOLOGY] and "Read me" in wb.sheetnames)
got = XL.read(book)
check("it reads back by list, the meaning kept (LO3)", [r["term"] for r in got[XL.ACRONYMS]] == ["KQw"] and got[XL.ACRONYMS][0]["meaning"] == "Kestrel Quick Wing"
      and [r["term"] for r in got[XL.TERMINOLOGY]] == ["Herein"])
check("the shared workbook is not touched", XL.read()[XL.ACRONYMS] == [] and not os.path.exists(XL.path()))

res = {"KQw": {"status": "NEW CANDIDATE"}, "KQW": {"status": "NEW CANDIDATE"}, "HEREIN": {"status": "NEW CANDIDATE"},
       "KZZ": {"status": "NEW CANDIDATE", "effort": "In the list"}}
n = SK.apply_effort(res, book)
check("a scan leaves the effort's terms out of To decide: as written, and a word in any capitals", n == 2 and SK.is_skipped(res["KQw"])
      and SK.is_skipped(res["HEREIN"]) and not SK.is_skipped(res["KQW"]) and res["KQw"]["status"] == SK.HERE, res)
check("where it is left out says the effort's list", XL.where_left_out("KQw", S) == ("effort", XL.ACRONYMS) and XL.where_left_out("KQW", S) is None)
check("a draft check leaves both out", "Kqw." in XL.leaves_out(S) and "herein" in XL.leaves_out(S) and "KZZ" not in XL.leaves_out(S))
XL.remove(XL.TERMINOLOGY, ["HEREIN"], book)
SK.apply_effort(res, book)
check("deleting its row brings it back to decide", not SK.is_skipped(res["HEREIN"]) and res["HEREIN"]["status"] == "NEW CANDIDATE", res["HEREIN"])

XL.add(XL.ACRONYMS, [{"term": "KQw"}], None)
check("on the shared workbook too: the shared one is named first", XL.where_left_out("KQw", S) == ("every", XL.ACRONYMS))
check("the list is worked out: an ordinary word goes to Terminology", XL.tab_for("WARNING") == XL.TERMINOLOGY and XL.tab_for("warning") == XL.TERMINOLOGY
      and XL.tab_for("KQw") == XL.ACRONYMS and XL.tab_for("Inc.") == XL.ACRONYMS)

n = sum(checks)
print(f"TEST EXCLUSIONLISTS 41890 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
