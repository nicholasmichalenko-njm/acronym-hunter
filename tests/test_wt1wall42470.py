"""4.247.0 (WT1 of claude/stationkeeper-acronyms-direction.md, "Right forms on the Wall of Truth"): the wall's check
counts capitals where a Never write form differs from the right one only by capitals (PoP, never POP: POP is flagged,
PoP is not), keeps ignoring capitals for other wrong forms, and reads the text the reader kept for the pictures in our
drafts (a figure that says POP is flagged as in a picture)."""
import io, os, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import walloftruth as WT, effortrec as R, docxw

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


tmp = tempfile.mkdtemp()
rec = R.Record(os.path.join(tmp, "e")); os.makedirs(rec.folder)
pop = WT.add(rec, "Period of performance", "PoP", "Term", [], ["POP", "P.O.P."])
cus = WT.add(rec, "Customer", "the Government", "Term", [], ["the client"])
check("only capitals apart: a case-only wrong form", WT.case_only("POP", "PoP") and not WT.case_only("P.O.P.", "PoP")
      and not WT.case_only("PoP", "PoP"))
doc = docxw.Doc()
doc.heading("1.1 Schedule", 2)
doc.para("The PoP starts in May. The POP ends in 2028. Our pop music budget is zero. The Client and the client agree. "
         "See P.O.P. dates.")
p = os.path.join(tmp, "Volume II.docx"); doc.save(p)
found = WT.check(rec, [("Volume II", p)], ["1.1 Schedule"], pictures={})
got = sorted((f["label"], f["found"]) for f in found)
check("POP is flagged, PoP and pop are not", ("Period of performance", "POP") in got
      and not any(f["found"] in ("PoP", "pop") for f in found) and sum(1 for f in found if f["found"] == "POP") == 1, got)
check("a wrong form with more than capitals apart still ignores capitals", sum(1 for f in found if f["label"] == "Customer") == 1
      and any(f["found"] == "P.O.P." for f in found), got)
check("the problem names the reason", any("incorrect letter case" in f["problem"] for f in found if f["found"] == "POP"),
      [f["problem"] for f in found])
# pictures: the text kept for a draft's figures
pics = {p: [("Figure 3", "Program schedule POP and milestones"), ("Figure 4", "PoP 60 months")]}
found2 = WT.check(rec, [("Volume II", p)], ["1.1 Schedule"], pictures=pics)
inpic = [f for f in found2 if f.get("picture")]
check("a picture's text is read: POP in Figure 3 flagged, PoP in Figure 4 not",
      len(inpic) == 1 and inpic[0]["section"] == "Figure 3" and inpic[0]["found"] == "POP", inpic)
check("... and says it is in a picture", "picture" in inpic[0]["problem"] if inpic else False)
# the kept picture text is read from the docx's pictures by their key
from PIL import Image
buf = io.BytesIO(); Image.new("RGB", (8, 6), (200, 10, 10)).save(buf, "PNG"); png = buf.getvalue()
p2 = os.path.join(tmp, "Volume III.docx")
with zipfile.ZipFile(p, "r") as zi, zipfile.ZipFile(p2, "w") as zo:
    for it in zi.infolist():
        zo.writestr(it, zi.read(it.filename))
    zo.writestr("word/media/image1.png", png)
import hashlib
key = hashlib.sha1(png).hexdigest()               # 4.362.0: as the reader keeps it (picpool)
got_keys = []
texts = WT.picture_texts(p2, lambda k: (got_keys.append(k), "POP chart")[1])
check("picture_texts reads each picture's kept text by its key", got_keys == [key] and texts == [("Picture 1", "POP chart")], texts)
check("a draft that cannot be opened gives no pictures", WT.picture_texts(os.path.join(tmp, "none.docx"), lambda k: "x") == [])
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
