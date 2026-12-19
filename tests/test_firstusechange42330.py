"""FT-B (open item 198; claude/stationkeeper-acronyms-direction.md, "First use tightened", design 5). His answer FT5
(2026-12-18 20:05 MT): "Before and after, plus Change the fix". A finding's fix shown before and after; Change the fix...
makes what he types the fix: kept for the volume by the finding (its sentence), used in the copy, written for Word as the
finding's edits; Back to the suggested fix undoes it. Fictional content (Kestrel)."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import acrfix, firstusefix as FX
from docx import Document

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
LIST = [("KGS", "Kestrel Ground Station"), ("KPO", "Kestrel Program Office")]
ACR = {"KGS", "KPO"}


def draft(name):
    d = Document()
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The KGS links the sites. The KGS hands over. The KGS reports to the KPO.")
    d.add_paragraph("The Kestrel Program Office (KPO) leads. The KPO meets. The KPO plans.")
    p = os.path.join(tmp, name); d.save(p)
    return p


src = draft("v1.docx")
rep = acrfix.check(src, LIST, None, ACR, need=3)
kgs = next(f for f in rep["findings"] if f["term"] == "KGS")
e = kgs["edits"][0]

# 1. before and after
check("after(): the place as the fix leaves it", acrfix.after(e) == e["context"][:e["at"]] + "Kestrel Ground Station (KGS)"
      + e["context"][e["at"] + 3:], acrfix.after(e))
parts = acrfix.diff(e["context"], acrfix.after(e))
check("diff(): the words kept, taken out and put in, in order",
      "".join(t for k, t in parts if k != "del") == acrfix.after(e) and "".join(t for k, t in parts if k != "ins") == e["context"]
      and any(k == "ins" and "Kestrel Ground Station" in t for k, t in parts), parts)

# 2. a changed fix becomes an edit Word can find again
typed = acrfix.after(e).replace("Kestrel Ground Station (KGS)", "ground station (KGS)")
ne = acrfix.edit_from(e, typed)
check("edit_from(): one edit at the same place, its find a whole word of the draft, its replace what he typed",
      ne["para"] == e["para"] and ne["context"] == e["context"] and ne["find"] and ne["find"] in e["context"]
      and acrfix.after(ne) == typed, ne)

# 3. kept for the volume, by the finding
ws_store = {}


class WS:
    def get(self, k, d=None):
        return ws_store.get(k, d)

    def set(self, k, v):
        ws_store[k] = v


ws = WS()
FX.set_changed(ws, "Volume 1", kgs, [ne])
fs = FX.apply_changed(ws, "Volume 1", acrfix.check(src, LIST, None, ACR, need=3)["findings"])
k2 = next(f for f in fs if f["term"] == "KGS")
check("apply_changed(): the next reading of the same draft takes the changed fix", k2.get("changed") is True
      and k2["edits"] == [ne] and k2.get("suggested") == kgs["edits"], k2)
check("... other findings keep their own fix", next(f for f in fs if f["term"] == "KPO").get("changed") is None)

# 4. the copy uses the changed fix
out = acrfix.fix(src, os.path.join(tmp, "v1 (first use).docx"), [k2])
with zipfile.ZipFile(out) as z:
    x = z.read("word/document.xml").decode("utf-8")
check("the copy has what he typed, as tracked changes", "ground station" in x and "<w:ins " in x
      and "Kestrel Ground Station" not in x, x[-1500:])
d = Document(out)
check("... nothing else in the draft changed", "The KPO meets" in d.paragraphs[2].text)

# 5. back to the suggested fix
FX.set_changed(ws, "Volume 1", kgs, None)
fs = FX.apply_changed(ws, "Volume 1", acrfix.check(src, LIST, None, ACR, need=3)["findings"])
check("Back to the suggested fix: the finding's own edits again", next(f for f in fs if f["term"] == "KGS").get("changed") is None)

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
