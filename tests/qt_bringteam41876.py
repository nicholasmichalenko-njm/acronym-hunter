"""4.187.6 (MX7; his answer "List it, don't take it", 2026-12-14 10:15 MT): Bring the edited matrix back, given a By
section export where a team column holds a value, lists that value as not taken (its row, its column and why: a team
column comes back from a By requirement export) and takes nothing, so nothing is dropped without a word. Offscreen for
the list's words. Fictional content (Kestrel)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
import test_matrixver373 as TM                                  # its outline effort and its workbook editor
import copy, json
import matrixdesign as MD, matrixversions as MV, setupdoc as SD
from PySide6.QtWidgets import QApplication

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


M, ep = TM.M, TM.effort_path
d = MD.default("outline")
d["columns"].append({"key": MD.CUSTOM + "Reviewer", "heading": "Reviewer"})
out = os.path.join(TM.tmp, "Kestrel_By_Section_Team.xlsx")
MD.export(M, out, d, "Kestrel")
MV.record(M, out, d, ep)
TM.edit(out, {("Response Section No. Item", "1.1 Ground", "Reviewer"): "Kim Reyes",
              ("Response Section No. Item", "1.1 Ground", TM.H["page_alloc"]): "7"})
ch = MV.compare(M, out, effort_path=ep)
nt = [c for c in ch if c["kind"] == MV.NOT_TAKEN]
check("MX7 the team column's value is listed as not taken", len(nt) == 1 and nt[0]["what"] == "Reviewer" and nt[0]["new"] == "Kim Reyes"
      and nt[0]["label"].startswith("1.1 Ground"), [(c["kind"], c.get("what"), c.get("new"), c.get("label")) for c in ch])
check("MX7 ... with why", nt and "By requirement" in nt[0].get("why", ""), nt)
check("MX7 the column's value is not a change to take", not [c for c in ch if c["kind"] == "Changed" and c.get("what") == "Reviewer"])
check("MX7 a blank team cell is not listed", all(c["label"].startswith("1.1 Ground") for c in nt))
before = json.dumps(SD.setup_of(M), sort_keys=True, default=str), json.dumps(M.items, sort_keys=True, default=str)
n = MV.accept(M, [c for c in ch if c["kind"] == MV.NOT_TAKEN], {c["i"]: "theirs" for c in nt}, effort_path=ep)
check("MX7 taken even when picked: nothing comes in from it", n == 0 and json.dumps(M.items, sort_keys=True, default=str) == before[1])
check("MX7 the other values still come in", MV.accept(M, ch, {}, effort_path=ep) == 1)

app = QApplication.instance() or QApplication([])
from skqt.versionsview import ChangesTable
for c in ch:
    c["section"] = str(c.get("label") or "")
t = ChangesTable(ch)
r = next(i for i, c in enumerate([c for c in ch]) if c["kind"] == MV.NOT_TAKEN)
words = t.item(r, 0).text()
check("MX7 the list says not taken, the column and why", "Not taken" in words and "Reviewer" in words and "By requirement" in words, words)
cb = t.cellWidget(r, 4)
check("MX7 its pick is Not taken only", cb is not None and [cb.itemText(i) for i in range(cb.count())] == ["Not taken"] and not cb.isEnabled(),
      cb and [cb.itemText(i) for i in range(cb.count())])
print(f"QT BRING TEAM 41876 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
