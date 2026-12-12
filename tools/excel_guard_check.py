"""Does Excel itself refuse what the workbook's rules say it refuses? (4.175.0, RA1; run on a PC with Excel, before a
release that changes bookguard.dress or the effort's own workbook, effortbookfile.write.) Writes a Global Standards
workbook with fictional styles and, from 4.177.0, a fictional effort's Effort Record workbook (4.182.0: its Tasks, Meetings, Topics and Notes tabs too; 4.183.0: Acronyms and Decisions) into a temporary
folder, opens each in Excel through PowerShell's COM support (hidden, macros off, never saved), puts values in cells and
asks Excel whether each passes its data validation (Range.Validation.Value). Prints one line per value and
EXCEL_GUARD_OK or EXCEL_GUARD_FAILED. Offline: no network is used or needed."""
import json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

PS = r"""
$ErrorActionPreference = 'Stop'
$app = New-Object -ComObject Excel.Application
try {
  $app.Visible = $false; $app.DisplayAlerts = $false
  try { $app.AutomationSecurity = 3 } catch {}
  $wb = $app.Workbooks.Open($env:SK_BOOK)
  $bad = 0
  foreach ($t in (Get-Content -LiteralPath $env:SK_TESTS -Raw | ConvertFrom-Json)) {
    $r = $wb.Worksheets.Item($t.tab).Range($t.cell)
    [void]$r.GetType().InvokeMember('Value2', [Reflection.BindingFlags]::SetProperty, $null, $r, @($t.value))
    $got = [bool]$r.Validation.Value
    $ok = ($got -eq [bool]$t.expect)
    if (-not $ok) { $bad++ }
    Write-Output ("{0} {1}!{2} {3} = {4}: Excel says {5}, expected {6}" -f $(if ($ok) {'ok  '} else {'FAIL'}), $t.tab, $t.cell, $t.column, $t.value, $got, [bool]$t.expect)
  }
  $wb.Close($false)
  if ($bad) { Write-Output "BOOK_FAILED $bad" } else { Write-Output "BOOK_OK" }
} finally {
  try { $app.Quit() } catch {}
  try { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) } catch {}
}
"""


def main():
    import openpyxl
    from openpyxl.utils import get_column_letter
    import prodrules as PRL
    import standardsbook as SB
    d = tempfile.mkdtemp(prefix="sk_guard_")
    c = PRL.load(d)["company"]
    c["style_defs"] = {"Heron Body": {"type": "paragraph", "font": "Arial", "size": 11, "jc": "both", "bold": False}}
    book = os.path.join(d, "Global Standards.xlsx")
    SB.write(book, c, [])
    ws = openpyxl.load_workbook(book)["Styles"]
    head = [x.value for x in ws[1]]

    def cell(col):
        return f"{get_column_letter(head.index(col) + 1)}2"

    tests = [("Alignment", "Left", True), ("Alignment", "Sideways", False),
             ("Size (pt)", 12, True), ("Size (pt)", 4000, False), ("Size (pt)", "big", False), ("Size (pt)", "'=table_size", True),
             ("Bold", True, True), ("Bold", "TRUE", True), ("Bold", "maybe", False)]
    rows = [{"tab": "Styles", "cell": cell(col), "column": col, "value": v, "expect": e} for col, v, e in tests if col in head]
    record, more = effort_record(d)
    if not sys.platform.startswith("win"):
        print("EXCEL_GUARD_SKIPPED not Windows"); return 0
    ok = ask(d, book, rows, "standards") and ask(d, record, more, "record")
    print("EXCEL_GUARD_OK" if ok else "EXCEL_GUARD_FAILED")
    return 0 if ok else 1


def effort_record(d):
    """4.177.0 (ER1): a fictional effort's own workbook and what Excel must say about values typed into it."""
    import openpyxl
    import effortbookfile as F
    stages = ["Intake", "Red team"]
    facts = {F.DUE_DATE: "2026-12-15", F.DUE_TIME: "14:00", F.ZONE: "MT", F.PM: "Pat Lee", F.OPP: "", F.STAGE: "Intake"}
    state = {"facts": facts, "order": list(facts),
             "events": [{"id": "a1", "kind": "Meeting", "date": "2026-11-02", "start": "09:00", "end": "", "zone": "MT",
                         "title": "Kickoff", "owner": "", "stage": "", "location": "", "details": ""}],
             "tasks": [{"id": "t1", "title": "Order the binders", "owner": "", "due": "2026-11-20", "stage": "Intake",
                        "status": "Not started", "about": "", "notes": ""}],
             "meetings": [{"id": "m1", "date": "2026-11-02", "start": "09:00", "end": "", "zone": "MT", "title": "Kickoff",
                           "participants": "Pat Lee", "notes": "Agenda"}],
             "topics": [{"id": "p1", "meeting": "m1", "text": "Pick the template", "kind": "Action", "owner": "", "status": "Open",
                         "target": ""}],
             "notes": [{"id": "n1", "text": "Use the blue cover.", "label": "", "who": "Pat Lee", "at": "2026-11-02T09:30",
                        "kind": "Note", "status": "", "answer": ""}],              # 4.182.0 (ER2): the four tabs
             "acronyms": [{"id": "HGS", "term": "HGS", "definition": "Heron Ground Segment", "type": "Acronym", "alts": "",
                           "status": "In the list", "notes": "", "source": "", "doc": "", "wording": "", "others": "",
                           "volumes": "", "first_use": "", "filled": ["", "", "", ""]}],
             "decisions": [{"id": "d1", "term": "HGS", "kind": "Other", "note": "Check the figure", "where": "", "words": "",
                            "filled": ["", "", "", ""]}]}                        # 4.183.0 (ER3): Acronyms and Decisions
    book = os.path.join(d, "Heron_Effort_Record.xlsx")
    F.write(book, state, "Heron", stages)
    ws = openpyxl.load_workbook(book)[F.EFFORT]
    at = {r[0].value: f"B{r[0].row}" for r in ws.iter_rows(min_row=2) if r[0].value}
    day = 46371                                              # 15 December 2026 as Excel holds a day
    tests = [(F.CALENDAR, "F2", "Kind", "Review", True), (F.CALENDAR, "F2", "Kind", "Task", False),
             (F.CALENDAR, "B2", "Date", day, True), (F.CALENDAR, "B2", "Date", "soon", False),
             (F.CALENDAR, "C2", "Start time", 0.5, True), (F.CALENDAR, "C2", "Start time", "after lunch", False),
             (F.CALENDAR, "B400", "Date", "soon", False),
             (F.EFFORT, at[F.DUE_DATE], F.DUE_DATE, day, True), (F.EFFORT, at[F.DUE_DATE], F.DUE_DATE, "later", False),
             (F.EFFORT, at[F.DUE_TIME], F.DUE_TIME, 0.75, True), (F.EFFORT, at[F.DUE_TIME], F.DUE_TIME, "end of day", False),
             (F.EFFORT, at[F.STAGE], F.STAGE, "Red team", True), (F.EFFORT, at[F.STAGE], F.STAGE, "Purple team", False),
             ("Tasks", "G2", "Status", "Done", True), ("Tasks", "G2", "Status", "Someday", False),
             ("Tasks", "D2", "Due date", day, True), ("Tasks", "D2", "Due date", "soon", False),
             ("Tasks", "F2", "Stage", "Red team", True), ("Tasks", "F2", "Stage", "Purple team", False),
             ("Meetings", "B2", "Date", day, True), ("Meetings", "B2", "Date", "soon", False),
             ("Topics", "D2", "Kind", "Decision", True), ("Topics", "D2", "Kind", "Idea", False),
             ("Topics", "F2", "Status", "Considered", True), ("Topics", "F2", "Status", "Later", False),
             ("Notes", "F2", "Kind", "Question", True), ("Notes", "F2", "Kind", "Idea", False),
             ("Notes", "G2", "Status", "Resolved", True), ("Notes", "G2", "Status", "Closed", False),
             ("Acronyms", "F2", "Status", "Not a term", True), ("Acronyms", "F2", "Status", "Maybe", False),
             ("Decisions", "C2", "Decision", "Left out here", True), ("Decisions", "C2", "Decision", "Ignore", False)]
    return book, [{"tab": t, "cell": c, "column": col, "value": v, "expect": e} for t, c, col, v, e in tests]


def ask(d, book, rows, tag):
    """Excel's own answer for each value, printed one a line. True when every one is as expected."""
    tf = os.path.join(d, f"tests_{tag}.json")
    with open(tf, "w", encoding="utf-8") as f:
        json.dump(rows, f)
    env = dict(os.environ, SK_BOOK=book, SK_TESTS=tf)
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", PS],
                       env=env, capture_output=True, text=True, timeout=300)
    print(r.stdout.strip()); print(r.stderr.strip()[:2000])
    return "BOOK_OK" in r.stdout


if __name__ == "__main__":
    sys.exit(main())
