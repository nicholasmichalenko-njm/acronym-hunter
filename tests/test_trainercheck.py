"""TR2 (4.162.0): the slim trainer's Check step shows only the lines worth a look (Claude's call on the reader training
direction, 2026-12-07): a line two people corrected differently, a correction the reader already reads right, and a
line whose picture is too small or blank. Everything else is taught unless dropped. Without windows; fictional lines."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import trainercheck as TC
from PIL import Image, ImageDraw

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


tmp = tempfile.mkdtemp()


def pic(name, size=(80, 24), blank=False):
    im = Image.new("RGB", size, "white")
    if not blank:
        ImageDraw.Draw(im).text((2, 2), "KSTR", fill="black")
    im.save(os.path.join(tmp, name))
    return name


rows = [{"rel": pic("a.png"), "text": "KSTL", "read": "KSTR", "rejected": False},
        {"rel": pic("b.png"), "text": "KST1", "read": "KSTR", "rejected": False},          # two people, two answers
        {"rel": pic("c.png"), "text": "OSPR", "read": "OSPR", "rejected": False},          # already read right
        {"rel": pic("d.png", (6, 5)), "text": "HRN", "read": "HPN", "rejected": False},     # too small
        {"rel": pic("e.png", blank=True), "text": "EGRT", "read": "E6RT", "rejected": False},  # blank
        {"rel": pic("f.png"), "text": "TT&C", "read": "TT8C", "rejected": False},          # nothing to look at
        {"rel": "missing.png", "text": "SOW", "read": "S0W", "rejected": False}]           # no picture at all
got = {x["rel"]: why for x, why in TC.worth_a_look(rows, tmp)}
check("two people corrected the same reading differently: both lines", got.get("a.png") == got.get("b.png") == TC.DIFFERENT, got)
check("a correction the reader already reads right", got.get("c.png") == TC.SAME)
check("a picture too small", got.get("d.png") == TC.SMALL)
check("a blank picture", got.get("e.png") == TC.BLANK)
check("a picture that is not there", got.get("missing.png") == TC.NONE)
check("everything else is not shown", "f.png" not in got)
rows[0]["rejected"] = True
got = {x["rel"]: why for x, why in TC.worth_a_look(rows, tmp)}
check("a dropped line is still shown, so it can be kept again", got.get("a.png") == TC.DIFFERENT, got)
check("the reasons are said in plain words", all(w and w[0].isupper() and w.endswith(".") is False for w in TC.REASONS))

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
