"""LR1 (4.165.0, claude/stationkeeper-acronyms-direction.md): an accepted picture find is a confirmed reading. efftrain
keeps a sample of kind "confirmed" only with its picture (a typed find keeps nothing); What is saved to teach counts
them; Learn from an effort turns each sample with a picture and the right text (misread, missed, confirmed) into a
line the reader is taught from. Without windows; fictional terms (the Kestrel set)."""
import os, sys, tempfile
from types import SimpleNamespace
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import secure, sensitivity as S
import efftrain as ET
import trainerlink as TL
from PIL import Image

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
root = os.path.join(tmp, "Kestrel")
os.makedirs(root)
s = SimpleNamespace(ws=SimpleNamespace(root=root), effort=object())
img = Image.new("RGB", (60, 18), "white")
was = (secure.ACTIVE, secure.EFFORT_LEVEL)
secure.ACTIVE, secure.EFFORT_LEVEL = False, S.CUI

check("confirmed is a kind of sample", "confirmed" in ET.KINDS and "confirmed" in ET.TEACH)
check("a confirmed reading with no picture (a typed find) keeps nothing",
      ET.add(s, "confirmed", "MOC", "MOC", ["Kestrel_Technical_Volume.docx"]) is None and not ET.load(root))
x = ET.add(s, "confirmed", "MOC", "MOC", ["Kestrel_System_Diagram.png (Image)"], crop=img)
check("a confirmed reading with its picture keeps the sample and the crop", x is not None and x["kind"] == "confirmed"
      and os.path.isfile(os.path.join(root, ET.CROPS, x["id"] + ".png")), x)
ET.add(s, "misread", "KSTR", "KSTL", ["Kestrel_System_Diagram.png (Image)"], crop=img)
ET.add(s, "not text", "II", "", ["Kestrel_System_Diagram.png (Image)"], crop=img)
n = TL.saved([root])
check("What is saved to teach counts corrections and confirmed readings apart", n == {"corrections": 2, "confirmed": 1, "efforts": 1}, n)

secure.EFFORT_LEVEL = S.SECRET
check("above CUI a confirmed reading keeps nothing (D27)", ET.add(s, "confirmed", "GEP", "GEP", ["x.png (Image)"], crop=img) is None)
secure.EFFORT_LEVEL = S.CUI

crops = os.path.join(tmp, "from_efforts_crops")
got = ET.learn([root], (), crops_to=crops)
saved = []
k = ET.to_lines(got, crops, save=lambda im, text, read, conf, src, box: saved.append((text, read, im.size)))
check("Learn from an effort: the misread and the confirmed reading become lines to teach; Not text does not",
      k == 2 and sorted(t for t, _r, _z in saved) == ["KSTL", "MOC"], saved)
check("... each line is the picture with the right text", all(z == (60, 18) for _t, _r, z in saved), saved)
check("a sample whose picture is missing is not a line", ET.to_lines([{"kind": "confirmed", "right": "GEP", "crop": "nothere.png"}],
                                                                     crops, save=lambda *a: saved.append(a)) == 0)

secure.ACTIVE, secure.EFFORT_LEVEL = was
print(f"{sum(checks)}/{len(checks)} passed")
print(f"TEST EFFTRAIN CONFIRMED {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
