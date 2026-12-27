"""4.356.0 (open item D62: 2): 11 by 17 foldouts among letter pages are noted, not counted as pages to fix before the upload, unless
the customer says foldouts are not allowed or the whole file is that size. And how the time left to the deadline is said.
Fictional content."""
import datetime, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import branding as BR, finalcheck as FC, formatread as FT, pkgcheck as PK, submithold as SH
import pypdfium2 as pdfium

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()


def pdf(name, sizes):
    p = os.path.join(tmp, name); d = pdfium.PdfDocument.new()
    for w, h in sizes:
        d.new_page(w, h)
    d.save(p); d.close()
    return p


L, F, A4 = (612, 792), (1224, 792), (595, 842)
mixed = pdf("Kestrel_VolI.pdf", [L, L, F, F, L])
size = lambda f: [x for x in f["problems"] if "page size" in x]
f = PK.check([mixed])["files"][0]
check("foldouts among letter pages are no problem", not size(f), f["problems"])
check("... they are noted, with their pages", any("11 x 17 foldouts: pages 3, 4" in n for n in f["notes"]), f["notes"])
f = PK.check([pdf("Kestrel_VolII.pdf", [L, F, A4])])["files"][0]
check("another size is still a problem, on its own page", size(f) == ["page size A4 on page 3 (expected Letter)"], f["problems"])
f = PK.check([pdf("Kestrel_VolIII.pdf", [F, F])])["files"][0]
check("a whole file of that size is a problem", size(f) and "Tabloid" in size(f)[0], f["problems"])
no = [{"kind": "Format", "subject": FT.FOLDOUTS, "value": "Not allowed"}]
f = PK.check([mixed], no)["files"][0]
check("the customer refuses foldouts: a problem that says so", size(f) == ["page size 11 x 17 on pages 3, 4 (the customer does not allow foldouts)"], f["problems"])
check("... held by the page size rule", SH.problem_rule(size(f)[0]) == "S-page_size")
unsure = [dict(no[0], holds=False)]
check("a rule only read and not confirmed does not refuse them", not size(PK.check([mixed], unsure)["files"][0]))
yes = [{"kind": "Format", "subject": FT.FOLDOUTS, "value": "11 x 17"}]
check("allowed by the customer: no problem", not size(PK.check([mixed], yes)["files"][0]))
limit = [{"kind": "Page limit", "subject": "Volume I", "value": "3 pages"}]
check("the page limit still counts them", any("5 pages, over the 3-page limit" in x for x in PK.check([pdf("Volume I.pdf", [L, L, F, F, L])], limit)["files"][0]["problems"]))

line = lambda rows: next(x for x in FC.run({"name": "Kestrel", "docx": "", "pdf": mixed}, {"rows": rows, "first": False})["lines"] if x["check"] == "Page size")
got = line([])
check("Submission Check's page size line passes and names the foldouts", got["status"] == FC.PASS and "11 x 17 foldouts: pages 3, 4" in got["detail"], got)
got = line(no)
check("... and fails when they are refused", got["status"] == FC.FAIL and "pages 3, 4" in got["detail"], got)

say = BR.time_left
check("no due date: nothing said", say(None) == "")
check("days left", say((20, 1, 53, 0)) == "20 days left" and say((1, 5, 0, 0)) == "1 day 5 hours left", (say((20, 1, 53, 0)), say((1, 5, 0, 0))))
check("the last day in hours and minutes", say((0, 1, 59, 30)) == "1 hour 59 minutes left" and say((0, 0, 1, 0)) == "1 minute left", say((0, 1, 59, 30)))
check("the last minute", say((0, 0, 0, 20)) == "Less than a minute left")
check("past it", say(("passed", 0)) == "The due time has passed")

print(f"FOLDOUTS 43560 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
