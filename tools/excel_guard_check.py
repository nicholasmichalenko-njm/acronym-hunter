"""Does Excel itself refuse what the workbook's rules say it refuses? (4.175.0, RA1; run on a PC with Excel, before a
release that changes bookguard.dress.) Writes a Global Standards workbook with fictional styles into a temporary
folder, opens it in Excel through PowerShell's COM support (hidden, macros off, never saved), puts values in cells and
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
  if ($bad) { Write-Output "EXCEL_GUARD_FAILED $bad" } else { Write-Output "EXCEL_GUARD_OK" }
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
    tf = os.path.join(d, "tests.json")
    with open(tf, "w", encoding="utf-8") as f:
        json.dump(rows, f)
    if not sys.platform.startswith("win"):
        print("EXCEL_GUARD_SKIPPED not Windows"); return 0
    env = dict(os.environ, SK_BOOK=book, SK_TESTS=tf)
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", PS],
                       env=env, capture_output=True, text=True, timeout=300)
    print(r.stdout.strip()); print(r.stderr.strip()[:2000])
    return 0 if "EXCEL_GUARD_OK" in r.stdout else 1


if __name__ == "__main__":
    sys.exit(main())
