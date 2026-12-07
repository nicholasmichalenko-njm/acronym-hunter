"""TR0 (4.160.0): Send training data... carries every allowed effort's fixes made in the moment (training_samples.json and
its crops, efftrain); Stationkeeper Training's Import training data... takes them in beside Learn from an effort, the
same sample twice counting once. Only efforts whose sensitivity is set and at most CUI; customer file names and effort
names are coded; a crop name that leaves its folder is refused. Without windows; the Kestrel and Osprey fictional sets."""
import io, json, os, sys, tempfile, zipfile
from types import SimpleNamespace
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import secure, sensitivity as S
import efftrain as ET, trainpack as TP, workspace as W, effort as E, effortrec as R, branding as BR
from PIL import Image

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
img = Image.new("RGB", (40, 16), "white")


def effort(name, sens):
    d = os.path.join(tmp, name); os.makedirs(d)
    lp = os.path.join(d, f"{name}_Effort_List.xlsx")
    L = E.EffortList(lp, name); L.pending = True; L.save()
    root = W.data_dir_for(lp); os.makedirs(root, exist_ok=True)
    if sens:
        BR.set_identity(R.Record(root), sensitivity=sens)
    secure.EFFORT_LEVEL = S.CUI                 # as if each was open and allowed when the fix was made
    s = SimpleNamespace(ws=SimpleNamespace(root=root), effort=object())
    ET.add(s, "misread", "KSTR", "KSTL", [f"{name}_Technical_Volume.pdf (p.1)"], crop=img)
    ET.add(s, "missed", "", name[:3].upper() + "-9", [f"{name}_Technical_Volume.pdf (p.4)"])
    return name, lp, root


secure.ACTIVE = False
kes, osp, unset = effort("Kestrel", "CUI"), effort("Osprey", "Secret"), effort("Heron", "")
secure.EFFORT_LEVEL = -1

# which efforts go: the gatherer's roots follow tp_effort_ok
reg = SimpleNamespace(names=lambda: ["Kestrel", "Osprey", "Heron"], get=lambda n: {"path": {"Kestrel": kes[1], "Osprey": osp[1], "Heron": unset[1]}[n]})
G = type("G", (TP.TrainingGather,), {})()
G.efforts, G.matrix = reg, None
roots = G.tp_effort_roots()
check("only an effort at most CUI with its sensitivity set gives its samples", roots == [kes[2]], roots)
check("... the others are named as left out", set(getattr(G, "tp_left_out", [])) >= {"Osprey", "Heron"}, G.__dict__.get("tp_left_out"))

g = TP.gather(config_dir=cfg, areas=["reading"], effort_roots=roots)
check("the reading area counts the effort's samples", g["counts"]["reading"] == 2, g["counts"])
out = os.path.join(tmp, "one.sktrain")
r = TP.build(out, cfg, app_version="4.160.0", acknowledged=True, areas=["reading"], effort_roots=roots, sensitivity="CUI")
z = zipfile.ZipFile(out)
names = set(z.namelist())
check("the pack carries the samples and their crops", {"effort_samples.json", "effort_crops.zip"} <= names, names)
raw = z.read("effort_samples.json").decode("utf-8")
smp = json.loads(raw)
check("... with the read and the right text", {(x["read"], x["right"]) for x in smp} == {("KSTR", "KSTL"), ("", "KES-9")}, smp)
check("... and no customer file name or effort name", "Kestrel" not in raw and "Technical_Volume" not in raw, raw[:200])
crops = zipfile.ZipFile(io.BytesIO(z.read("effort_crops.zip"))).namelist()
check("... one crop, named by the sample", crops == [next(x["crop"] for x in smp if x["crop"])], crops)
check("a second send has nothing new", TP.gather(config_dir=cfg, areas=["reading"], effort_roots=roots)["counts"]["reading"] == 0)
check("... unless Everything is ticked", TP.gather(config_dir=cfg, areas=["reading"], effort_roots=roots, everything=True)["counts"]["reading"] == 2)

# Stationkeeper Training takes them in
td = os.path.join(tmp, "training_data")
keep = os.path.join(td, "from_efforts.json")
got = TP.import_pack(out, os.path.join(td, "imported"), os.path.join(cfg, "learned.json"), samples_keep=keep)
kept = W.read_json(keep, {})
check("Import training data... keeps the samples beside Learn from an effort's", got["samples"] == 2 and len(kept.get("samples", [])) == 2, got)
check("... the crop is kept with them", os.path.isfile(os.path.join(td, "from_efforts_crops", crops[0])))
check("... and the misread letters are handed back for the fixes", got["misreads"] == [("KSTR", "KSTL")], got.get("misreads"))
got2 = TP.import_pack(out, os.path.join(td, "imported"), os.path.join(cfg, "learned.json"), samples_keep=keep)
check("the same pack twice: counted once", got2["samples"] == 0 and len(W.read_json(keep, {})["samples"]) == 2, got2)
learned = ET.learn([kes[2]], W.read_json(keep, {})["ids"])
check("Learn from an effort on the same effort: counted once too", learned == [], learned)

# a crop name that leaves its folder is not written
bad = os.path.join(tmp, "bad.sktrain")
cz = io.BytesIO()
with zipfile.ZipFile(cz, "w") as c:
    c.writestr("../escape.png", b"x")
parts = {"effort_samples.json": json.dumps([{"id": "abc123abc123", "kind": "missed", "read": "", "right": "KQZ", "where": "x",
                                             "crop": "../escape.png", "effort": "e"}]).encode(), "effort_crops.zip": cz.getvalue()}
man = {"format": TP.FORMAT, "version": 1, "sensitivity": "CUI", "files": {n: TP._sha(b) for n, b in parts.items()}}
with zipfile.ZipFile(bad, "w") as o:
    for n, b in parts.items():
        o.writestr(n, b)
    o.writestr("manifest.json", json.dumps(man))
got3 = TP.import_pack(bad, os.path.join(td, "imported"), os.path.join(cfg, "learned.json"), samples_keep=keep)
check("a crop named outside its folder is not written", not os.path.exists(os.path.join(td, "escape.png")) and got3["samples"] == 1, got3)

k2 = os.path.join(tmp, "k2.json")
new = ET.keep(k2, [{"id": "bbbbbbbbbbbb", "kind": "missed", "right": "KQ", "crop": "CON.png"}], {"CON.png": b"x"}, os.path.join(tmp, "c2"))
check("a crop name that is not a sample's own (a device name) is not written", new and new[0]["crop"] == ""
      and not os.path.exists(os.path.join(tmp, "c2")))
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
