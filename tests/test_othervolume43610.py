"""4.361.0 (G2 of the pressure test, W14): a section missing from its volume is looked for in the other volumes before it is
called missing, and the volume that holds it says where it was asked for. Fictional content."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import compliance as C, docxw, subsections as SS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()


class M:
    name = "Kestrel"
    outline = C.parse_outline("Volume I: Technical\n1 Introduction\n2 Bus Design\nVolume II: Management\n1 Introduction\n2 Key Personnel\n3 Staffing\nVolume III: Past Performance")
    setup = None


def doc(name, heads):
    d = docxw.Doc()
    for t in heads:
        d.heading(t, 1); d.para("The Kestrel bus carries the payload.")
    p = os.path.join(tmp, name); d.save(p)
    return {"name": os.path.splitext(name)[0], "docx": p}


def say(vols):
    return [SS.outline_lines(v, {"matrix": M, "n_volumes": len(vols), "volumes": vols})[0] for v in vols]


one = doc("Kestrel Vol I.docx", ["Introduction", "Bus Design"])
two = doc("Kestrel Vol II.docx", ["Introduction", "Staffing"])
three = doc("Kestrel Vol III.docx", ["Contract One", "Key Personnel"])
a, b, c = say([one, two, three])
check("the volume it was asked for in says where it is", b["status"] == SS.FAIL and "2 Key Personnel is in Kestrel Vol III" in b["detail"], b["detail"])
check("... and does not call it missing", "Not in the volume" not in b["detail"], b["detail"])
check("the volume that holds it says where it was asked for", c["status"] == SS.FAIL and "“Key Personnel” is asked for in Volume II Management" in c["detail"], c["detail"])
check("a volume with nothing out of place is as before", a["status"] == SS.PASS, a["detail"])

two_ = doc("Kestrel Vol II b.docx", ["Key Personnel", "Staffing"])
a, b, c = say([one, two_, doc("Kestrel Vol III b.docx", ["Contract One"])])
check("another volume's own Introduction is not ours gone astray", "Not in the volume: 1 Introduction" in b["detail"] and "is in" not in b["detail"], b["detail"])

full = doc("Kestrel Vol II c.docx", ["Introduction", "Key Personnel", "Staffing"])
a, b, c = say([one, full, three])
check("there in both: nothing is out of place", b["status"] == SS.PASS and "asked for in" not in c["detail"], (b["detail"], c["detail"]))

ln = SS.outline_lines(two, {"matrix": M, "n_volumes": 3})[0]
check("checked alone, it is missing", "Not in the volume: 2 Key Personnel" in ln["detail"], ln["detail"])
own = doc("Kestrel Vol I d.docx", ["Introduction", "Bus Design", "Staffing"])
a, b, c = say([own, doc("Kestrel Vol II d.docx", ["Introduction", "Key Personnel"]), three])
check("a heading of another volume is not also listed as not in our outline", "“Staffing” is asked for in Volume II" in a["detail"] and "Not in our outline" not in a["detail"], a["detail"])
gone = {"name": "Kestrel Vol III", "docx": os.path.join(tmp, "gone.docx")}
check("a volume whose file is gone stops nothing", "Not in the volume: 2 Key Personnel" in say([one, two, gone])[1]["detail"])
print(f"OTHER VOLUME 43610 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
