"""4.383.0: small faults left by earlier releases, the part with no window (open items D118 and D121). Fictional (Kestrel)."""
import copy, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("ok  " if ok else "FAIL", name, "" if ok else info)


# ---------------------------------------------------------------- D118 (5): a deliverable with no id, and one with no type
import deliverables as DL
data = {"deliverables": [{"name": "Kestrel Test Plan"}, {"name": "Volume II", "id": "dl01"}, {"name": "SF 33", "kind": ""}, {"name": "Cost notes", "kind": "Customer file", "id": "dl01"}]}
again = copy.deepcopy(data); DL.mend(data); DL.mend(again); rows = data["deliverables"]
check("D118 (5): each row has an id of its own, and one that had an id keeps it", len({r["id"] for r in rows}) == 4 and rows[1]["id"] == "dl01", rows)
check("D118 (5): ... the same at every reading", rows == again["deliverables"])
check("D118 (5): a missing type comes from the name; one that is there stays", [r["kind"] for r in rows] == ["Plan", "Volume", "Form", "Customer file"], [r["kind"] for r in rows])

# ---------------------------------------------------------------- D121 (2): one part of a Word file is damaged inside the zip
import techedit as T
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
p = os.path.join(tmp, "Kestrel hurt.docx")
with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
    for n, root, t in (("document", "document", "Body"), ("header1", "hdr", "Robret Tanner"), ("header2", "hdr", "Dana Okafor"), ("footer1", "ftr", "Page")):
        z.writestr(f"word/{n}.xml", f"<w:{root} {W}><w:p><w:r><w:t>{t} {'kestrel ' * 20}</w:t></w:r></w:p></w:{root}>")
    at = z.getinfo("word/header1.xml")
with open(p, "r+b") as f:
    f.seek(at.header_offset + 30 + len(at.filename) + 12); f.write(b"\xff\x00\xff\x00")
try:
    got = [x["part"] for x in T.part_paras(p)]
except Exception as e:  # noqa: BLE001
    got = repr(e)
check("D121 (2): the headers and footers that can be read still are", got == ["word/header2.xml", "word/footer1.xml"], got)

print(f"{sum(checks)}/{len(checks)} passed"); sys.exit(0 if all(checks) else 1)
