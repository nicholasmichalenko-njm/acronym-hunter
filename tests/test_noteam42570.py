"""4.257.0: no list is named Team (his words 2026-12-20 10:57 MT: "Any list named with Team is incorrect. They are either
Global of Effort"; 11:06 MT: "Actually Effort Response Team"). The effort workbook's people tab is Effort Response Team, and
a workbook written before, with a Team tab, is still read and gets the new name when the app next writes it; the settings
backup zip is "Stationkeeper settings and Global lists", and the old name is still found. Fictional data only (Kestrel)."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "data")
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import openpyxl
import effortbook as EB, effortbookfile as EF, effortrec as R, workspace as W, keepsafe as KS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


SHOWN = {EF.CUSTOMER: "Kestrel Range Office", EF.SOLICITATION: "KRO-26-R-0042"}


def tick(ws, lst, name):
    return EB.tick(ws, lst, name, who="pat", shown=dict(SHOWN), put_shown=lambda v: SHOWN.update(v))


d = os.path.join(tmp, "one"); os.makedirs(d)
LST = os.path.join(d, "Kestrel_Effort_List.xlsx")
ws = W.Workspace(os.path.join(d, "appdata"), "Kestrel"); os.makedirs(ws.root, exist_ok=True)
rec = R.Record(ws.root); rec.add_member("Pat Lee", "Proposal Manager")
BOOK = EB.book_path(LST, "Kestrel")
tick(ws, LST, "Kestrel")
wb = openpyxl.load_workbook(BOOK)
check("the people tab is Effort Response Team, never Team", "Effort Response Team" in wb.sheetnames and "Team" not in wb.sheetnames, wb.sheetnames)
rm = " ".join(str(x[0] or "") for x in wb["Read me"].iter_rows(values_only=True))
check("... and the Read me names it", "Effort Response Team tab:" in rm)
# a workbook from before 4.257.0: its tab was called Team, and someone adds a person in Excel
wb["Effort Response Team"].title = "Team"
h = [c.value for c in wb["Team"][1]]
wb["Team"].append([{"Name": "Ana Ruiz", "Role": "Graphics"}.get(x) for x in h])
wb.properties.lastModifiedBy = "Ana Ruiz"
wb.save(BOOK); wb.close()
n = 0
while n < 6 and tick(ws, LST, "Kestrel") is not None:
    n += 1
names = [m["name"] for m in R.Record(ws.root).data.get("team", [])]
check("a Team tab written before is still read: the person added there joins the effort", names == ["Pat Lee", "Ana Ruiz"], names)
wb = openpyxl.load_workbook(BOOK)
check("... and the next write names the tab Effort Response Team, with no Team tab left",
      "Effort Response Team" in wb.sheetnames and "Team" not in wb.sheetnames
      and [r[1] for r in wb["Effort Response Team"].iter_rows(min_row=2, values_only=True)] == ["Pat Lee", "Ana Ruiz"], wb.sheetnames)
wb.close()


# ------------------------------------------------------------------ the settings backup
bk = os.path.join(tmp, "backups"); os.makedirs(bk)
for nm in ("Stationkeeper settings and team lists 2026-12-18.zip", "Stationkeeper settings and team lists 2026-12-19.zip"):
    zipfile.ZipFile(os.path.join(bk, nm), "w").close()
check("a backup folder from before 4.257.0: the old name is still found", os.path.basename(KS.latest_settings(bk)).endswith("2026-12-19.zip"))
zipfile.ZipFile(os.path.join(bk, "Stationkeeper settings and Global lists 2026-12-20.zip"), "w").close()
check("the newest by its date wins, under either name", os.path.basename(KS.latest_settings(bk)) == "Stationkeeper settings and Global lists 2026-12-20.zip")

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
