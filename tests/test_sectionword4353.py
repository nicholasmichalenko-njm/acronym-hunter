"""4.353.0, HT-4 (open item 274): our outline goes to Word with the effort data, so Update Field Codes can put a section's lost tag
back: each heading's ID, words, number and volume, from the matrix workbook as saved. Fictional content."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = tempfile.mkdtemp()
import compliance as C, effortdata as ED, pagefit as PF, partdata as PD, prodrules as PRL, setupdoc as SD

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
path = os.path.join(tmp, "Kestrel_Compliance_Matrix.xlsx")


class WS(dict):
    root = tmp

    def p(self, name):
        return os.path.join(tmp, name)


M = C.Matrix(path, "Kestrel")
M.outline = C.parse_outline("Volume I Technical\n1 Technical Approach\n1.1 Thermal Design\nVolume II Management\n1 Staffing")
SD.set_volumes(M, "several", heads=["Volume I Technical", "Volume II Management"])
M.outline.insert(1, {"num": "", "title": "Table of Contents", "level": 2, "kind": "element", "element": "toc"})
M.save()
ws = WS(compliance_path=path)
std = PRL.for_effort(tempfile.mkdtemp())
rows = PD.build("", std, ws)["sections"]
by = {r["words"]: r for r in rows}
check("each heading with its ID, words, number and volume", by.get("Thermal Design") == {"id": next(o["oid"] for o in M.outline if o["title"] == "Thermal Design"),
      "words": "Thermal Design", "number": "1.1", "volume": "Volume I Technical"} and by["Staffing"]["volume"] == "Volume II Management", rows)
check("a part Stationkeeper builds, such as the contents, is not one Word looks for", "Table of Contents" not in by, rows)
h = ED._designs_hash(ws, std)
check("nothing changed: the effort data is not written again", ED._designs_hash(ws, std) == h)
M.outline[2]["title"] = "Our Approach"; M.save()
os.utime(path, ns=(os.stat(path).st_atime_ns, os.stat(path).st_mtime_ns + 10**9))
check("a section renamed in our outline goes to Word", ED._designs_hash(ws, std) != h and any(r["words"] == "Our Approach" for r in PD.build("", std, ws)["sections"]))
check("no matrix: none, and nothing stops", PD.build("", std, WS())["sections"] == [] and PD.build("", std, None)["sections"] == [])
check("the page budgets still read", PF.budgets(ws) == [])
print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
