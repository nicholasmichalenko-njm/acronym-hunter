"""D27 (4.159.0): the effort's training samples honour its sensitivity. A fix made in the moment (efftrain.add) saves
nothing in SCIF-ready, nor for an effort above CUI or with its sensitivity not set; it saves for an effort at most CUI,
as the status line says. Without windows; fictional terms."""
import os, sys, tempfile
from types import SimpleNamespace
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import secure, sensitivity as S
import efftrain as ET
from PIL import Image

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


tmp = tempfile.mkdtemp()
s = SimpleNamespace(ws=SimpleNamespace(root=tmp), effort=object())
img = Image.new("RGB", (40, 16), "white")
was = secure.ACTIVE

secure.ACTIVE, secure.EFFORT_LEVEL = False, -1
check("sensitivity not set: no sample and no crop", ET.add(s, "misread", "KSTR", "KSTL", ["Kestrel.pdf (p.1)"], crop=img) is None
      and not os.path.exists(ET.path_of(tmp)) and not os.path.isdir(os.path.join(tmp, ET.CROPS)))
secure.EFFORT_LEVEL = S.SECRET
check("above CUI: no sample", ET.add(s, "misread", "KSTR", "KSTL", ["Kestrel.pdf (p.1)"], crop=img) is None
      and not os.path.exists(ET.path_of(tmp)))
secure.ACTIVE, secure.EFFORT_LEVEL = True, S.GB
check("SCIF-ready: no sample, even for a General business effort", ET.add(s, "not text", "~~", "", ["Kestrel.pdf (p.2)"]) is None
      and not os.path.exists(ET.path_of(tmp)))
secure.ACTIVE, secure.EFFORT_LEVEL = False, S.CUI
x = ET.add(s, "misread", "KSTR", "KSTL", ["Kestrel.pdf (p.1)"], crop=img)
check("a CUI effort keeps the sample and its crop", x is not None and len(ET.load(tmp)) == 1
      and os.path.isfile(os.path.join(tmp, ET.CROPS, x["id"] + ".png")))
secure.EFFORT_LEVEL = S.PROP
check("... and so does a Proprietary one", ET.add(s, "missed", "", "KSTL-2", ["Kestrel.pdf (p.3)"]) is not None
      and len(ET.load(tmp)) == 2)

secure.ACTIVE, secure.EFFORT_LEVEL = was, -1
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
