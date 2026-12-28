"""4.91.0 the Submission Check's report, engine only (standard library and the app's PDF reader): a line that waits for
the volume's PDF says Needs the PDF and is never a fail; each line names where it is fixed; the whole effort's lines (the
RFP's written rules, read only; the response elements; the package folder) with never a false pass; the last check kept
with each file's saved time, so a changed volume is named; the effort record read under either name. Fictional content."""
import datetime, os, sys, tempfile, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["AH_TEST"] = "1"
import finalcheck as FC

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
WNS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def docx(name, text):
    p = os.path.join(tmp, name)
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr("word/document.xml", f'<w:document {WNS}><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>')
    return p


v1 = docx("Volume I Technical.docx", "1 Technical Approach. KESTREL PROPRIETARY on every page.")
v2 = docx("Volume II Management.docx", "1 Management Approach.")

# ---- a volume with no PDF yet
r = FC.run({"name": "Volume I Technical", "docx": v1, "pdf": "", "exclude": []}, {})
need = [x for x in r["lines"] if x["status"] == FC.NEEDPDF]
check("no PDF yet: four lines say Needs the PDF", len(need) == 4 and {x["section"] for x in need} == {"Page limits", "PDF against Word", "Markings", "Files"}, need)
check("... none of them a fail, and the Word file's lines are still there", not any(x["status"] == FC.FAIL for x in need)
      and any(x["section"] == "Leftovers" for x in r["lines"]))
check("the counts hold all four results", set(r["counts"]) == set(FC.STATUSES) and sum(r["counts"].values()) == len(r["lines"]))
check("every line has a place to open, or none", all("open" in x for x in r["lines"]) and all((x["open"] or "") in dict(FC.OPENS, **{"": ""}) for x in r["lines"]))
check("leftovers open Checks in detail", next(x for x in r["lines"] if x["section"] == "Leftovers")["open"] == "checks")

# ---- the whole effort
w0 = FC.whole({})
check("nothing to say for the whole effort: no lines, never a pass", w0["lines"] == [] and w0["whole"] and w0["volume"] == FC.WHOLE)
rules = [{"text": 'Mark each page "KESTREL PROPRIETARY".', "check": "phrase", "phrase": "KESTREL PROPRIETARY", "done": False},
         {"text": "Pages shall be numbered consecutively.", "check": "final", "phrase": "", "done": False}]
w1 = FC.whole({"written": rules, "docx": [v1, v2]})
wl = w1["lines"][0]
check("written rules: a phrase missing from a volume is a fail that names it", wl["status"] == FC.FAIL and "Volume II Management.docx" in wl["detail"]
      and "Volume I Technical.docx" not in wl["detail"] and "1 for a person to tick" in wl["detail"] and wl["open"] == "checks", wl)
check("... and nothing is ticked by the report", not rules[0]["done"] and not rules[1]["done"])
w2 = FC.whole({"written": rules, "docx": [v1]})
check("the phrase in every volume, one rule not ticked: Needs a person", w2["lines"][0]["status"] == FC.HUMAN, w2["lines"])
w3 = FC.whole({"written": [dict(rules[0]), dict(rules[1], done=True)], "docx": [v1]})
check("every phrase found and the rest ticked: Pass", w3["lines"][0]["status"] == FC.PASS, w3["lines"])
w4 = FC.whole({"written": [rules[0]], "docx": []})
check("a phrase rule with no Word volume to look in: Needs a person, never a pass", w4["lines"][0]["status"] == FC.HUMAN, w4["lines"])
e0 = FC.whole({"elements": None})["lines"][0]
e1 = FC.whole({"elements": []})["lines"][0]
e2 = FC.whole({"elements": [{"volume": "Volume I", "check": "Missing", "element": "List of Figures"}]})["lines"][0]
check("response elements: no structure needs a person; none missing passes; one missing fails and is named",
      (e0["status"], e1["status"], e2["status"]) == (FC.HUMAN, FC.PASS, FC.FAIL) and "List of Figures" in e2["detail"], (e0, e1, e2))
p0 = FC.whole({"package": None})["lines"][0]
p1 = FC.whole({"package": {"files": [{}], "problems": 0, "missing": []}})["lines"][0]
p2 = FC.whole({"package": {"files": [{}], "problems": 0, "missing": ["SF 33"]}})["lines"][0]
check("the package folder: not chosen needs a person; clean passes; a required file missing fails",
      (p0["status"], p1["status"], p2["status"]) == (FC.HUMAN, FC.PASS, FC.FAIL) and "SF 33" in p2["detail"], (p0, p1, p2))

# ---- the last check
when = datetime.datetime(2026, 11, 29, 14, 2)
last = FC.stamp([r, w1], when)
vols = [{"docx": v1, "pdf": ""}]
check("the last check keeps its time, each file's saved time and the report", last["at"] == "2026-11-29 14:02" and v1 in last["files"] and len(last["reports"]) == 2)
check("nothing changed since", FC.changed(last, vols) == [])
check("as of: today's time, or the day", FC.as_of(last, datetime.date(2026, 11, 29)) == "today 14:02" and FC.as_of(last, datetime.date(2026, 12, 1)) == "Nov 29, 14:02"
      and FC.as_of({}) == "")
os.utime(v1, (time.time() + 90, time.time() + 90))
check("the Word file saved since: the volume is named", FC.changed(last, vols) == ["Volume I Technical"])
last2 = FC.stamp([r], when)
check("a PDF set since counts as changed", FC.changed(last2, [{"docx": v1, "pdf": os.path.join(tmp, "x.pdf")}]) == ["Volume I Technical"])

# ---- the record and the export
check("the effort record is read under either name", FC.logged("Submission Check: 1 volume(s), 0 fail") and FC.logged("Final Check: 2 volume(s), 1 fail")
      and not FC.logged("Package check"))
import navsteps, effortpath, inspect
check("... by the Overview's steps and the path too", '"Submission Check:"' in inspect.getsource(navsteps) and '"Submission Check:"' in inspect.getsource(effortpath))
xl = FC.export(os.path.join(tmp, "Submission Check.xlsx"), [r, w1], "Kestrel", when)
import openpyxl
wb = openpyxl.load_workbook(xl)
check("the export: its name on the Summary, Needs the PDF counted, a sheet for the whole effort, where each line is fixed",
      wb["Summary"]["A1"].value == "Submission Check" and wb["Summary"]["G2"].value == FC.NEEDPDF and wb["Summary"]["G3"].value == 4
      and FC.WHOLE in wb.sheetnames and wb[FC.WHOLE]["E1"].value == "Where it is fixed" and wb[FC.WHOLE]["E2"].value == "Checks in detail",
      wb.sheetnames)
n = sum(checks)
print(f"SUBMISSION REPORT 4910 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
