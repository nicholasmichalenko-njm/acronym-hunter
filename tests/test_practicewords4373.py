"""4.373.0 (PR-4): practice words for the trainer, drawn on this PC from the lists ticked (acronyms, units, part number
patterns) and mixed with the corrected lines; the new reader is scored by picture type and is worth keeping only when no
type gets worse. Trainer only, never in the SCIF edition; the drawn pictures are gone afterwards. Fictional."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["AH_TEST"] = "1"
from PIL import Image
import practicewords as PW
import scifbuild
import tess_train as T

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


tmp = tempfile.mkdtemp()
rows = [{"Term": t, "Category": c, "Action": a} for t, c, a in (
    [(f"K{x}{y}", "Acronym", "Include") for x in "ABCDEF" for y in "LMNP"] +
    [("ft-lbf", "Unit", "Include"), ("N·m", "Unit", "Include"), ("Ω", "Symbol", ""), ("NOTHERE", "Acronym", "Exclude"), ("KP-1042", "Acronym", "Include")])]
got = PW.words_of(rows, ["BRACKET KP-2207-3A", "NOTE 3", "TORQUE 12"])
check("acronyms: the terms, no unit, nothing left out", len(got["acronyms"]) == 24 and "NOTHERE" not in got["acronyms"], got["acronyms"])
check("units and symbols", got["units"] == ["N·m", "ft-lbf", "Ω"], got["units"])
check("part numbers: from the lists and the corrected lines, no plain number", got["parts"] == ["KP-1042", "KP-2207-3A"], got["parts"])
import random
s = {PW.shaped(random.Random(i), "KP-2207-3A") for i in range(30)}
import re
check("a pattern makes other numbers of the same shape", len(s) > 20 and all(re.fullmatch(r"KP-\d{4}-\dA", x) for x in s), s)
check("only what is ticked is used", PW.picked(got, ["units"]) == {"units": got["units"]} and PW.picked(got, []) == {})

taught, held = PW.make(os.path.join(tmp, "p"), got, n=60, per_type=8, seed=3)
check("the lines asked for, each a picture", len(taught) == 60 and all(os.path.isfile(p) and Image.open(p).size[0] > 10 for p, _t in taught))
check("a set held back for each type of picture", list(held) == [k for k, _t in PW.TYPES] and all(len(v) == 8 for v in held.values()), {k: len(v) for k, v in held.items()})
used = {w for _p, t in taught for w in t.split()}; tested = {w for v in held.values() for _p, t in v for w in t.split()}
back = {w for w in got["acronyms"] if w in tested}
check("a term it is tested on is never taught", back and not (back & used), back & used)
check("the same seed draws the same lines", [t for _p, t in PW.make(os.path.join(tmp, "q"), got, n=60, per_type=8, seed=3)[0]] == [t for _p, t in taught])
check("light on dark is dark", Image.open(held["dark"][0][0]).convert("L").resize((1, 1)).getpixel((0, 0)) < 128)
check("no font, no practice words, said plainly", PW.make(os.path.join(tmp, "r"), got, n=5, fonts=[]) == ([], {}))

# ---- the teaching: practice lines are taught, never the held-back ones; each type is scored before and after
tess = os.path.join(tmp, "tess"); os.makedirs(os.path.join(tess, "tessdata"))
for n in ("tesseract.exe", "lstmtraining.exe", "combine_tessdata.exe", "lstmeval.exe"):
    open(os.path.join(tess, n), "w").close()
open(os.path.join(tess, "tessdata", "eng.traineddata"), "w").close()
td = os.path.join(tmp, "td"); os.makedirs(os.path.join(td, "images"))
with open(os.path.join(td, "labels.txt"), "w", encoding="utf-8") as f:
    for i in range(40):
        Image.new("L", (90, 30), 255).save(os.path.join(td, "images", f"{i}.png")); f.write(f"images/{i}.png\tKDL link {i}\n")
seen, after = {}, {"small": 80.0}


def run(cmd, timeout=600):
    name = os.path.basename(cmd[0])
    if name == "tesseract.exe":
        open(cmd[2] + ".lstmf", "w").close()
    elif name == "lstmtraining.exe" and "--stop_training" in cmd:
        open(cmd[cmd.index("--model_output") + 1], "w").close()
    elif name == "lstmtraining.exe":
        seen["train"] = open(cmd[cmd.index("--train_listfile") + 1]).read().split()
        open(cmd[cmd.index("--model_output") + 1] + "_checkpoint", "w").close()
    elif name == "lstmeval.exe":
        lst = cmd[cmd.index("--eval_listfile") + 1]; seen[os.path.basename(lst)] = open(lst).read().split()
        new = os.path.basename(cmd[cmd.index("--model") + 1]) == "acronym.traineddata"
        kind = os.path.basename(lst).split("_", 1)[1] if "type_" in lst else ""
        right = after.get(kind, 95.0) if new else 90.0
        return 0, f"BCER eval={100 - right}, BWER eval={100 - right}".encode(), b""
    return 0, b"", b""


def teach(**kw):
    return T.train(tess, td, os.path.join(tmp, "out"), runner=run, practice=taught, checks=held, titles=dict(PW.TYPES), **kw)


r = teach()
n_taught = len(seen["train"])
check("corrected lines and practice lines are taught together", r["practice_lines"] == 60 and 60 < n_taught < 100, (r["practice_lines"], n_taught))
heldf = {x for k, v in seen.items() if k.startswith("list.type_") for x in v}
check("no held-back picture is taught", len(heldf) == 48 and not heldf & set(seen["train"]), len(heldf))
check("each type before and after, your corrected lines first", [x["type"] for x in r["types"]] == ["Your corrected lines"] + [t for _k, t in PW.TYPES]
      and r["types"][1]["before"] == 90 and r["types"][1]["after"] == 95 and r["types"][1]["lines"] == 8, r["types"])
check("one type got worse: not worth keeping, and it is named", r["better"] is False and r["worse"] == ["Small print"], (r["better"], r.get("worse")))
check("... in words", "Small print: 90% before, 80% after (worse)" in T.describe(r), T.describe(r))
after["small"] = 90.0
r = teach()
check("no type worse: worth keeping", r["better"] is True and r["worse"] == [])
r = T.train(tess, td, os.path.join(tmp, "out"), runner=run)
check("nothing ticked: taught as before", r["practice_lines"] == 0 and r["types"] == [] and r["better"] is True, r["types"])
import numpy as np
for kind, k in (("dark", 0), ("clean", 0)):
    T._prepare_line(held[kind][k][0], os.path.join(tmp, "p.png"))
    px = np.asarray(Image.open(os.path.join(tmp, "p.png")).convert("L"))[8:-8, 8:-8]
    check(f"{kind}: taught as dark letters on light, as Tesseract itself reads such a line", np.median(px) > 170, np.median(px))
check("never in the SCIF edition", "practicewords" in scifbuild.LEFT_OUT)
print(f"PRACTICE {sum(checks)} of {len(checks)} passed"); sys.exit(0 if all(checks) else 1)
