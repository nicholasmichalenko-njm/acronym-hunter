"""TR4 (4.163.0): readers from the linked folder. Share writes numbered versions whole (never edited); a PC takes the
newest sound one, once; a half-synced or changed version is skipped and the PC keeps the reader it has; after Put back
the same version is not taken again; a newer one is. Without windows."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import readerfolder as RF

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


tmp = tempfile.mkdtemp()
linked = os.path.join(tmp, "Linked"); os.makedirs(linked)
folder = RF.where(linked)
cfg = os.path.join(tmp, "config")
pack = os.path.join(tmp, "a.skknow"); open(pack, "wb").write(b"reader one")
check("nothing in the folder: nothing to take", RF.ready(cfg, folder) is None and RF.where("") == "")
m1 = RF.share(folder, pack, by="admin", note="Kestrel lines")
check("Share writes version 1 whole", m1["version"] == 1 and RF.read(folder, 1) and not any(n.endswith(".writing") for n in os.listdir(folder)))
got = []
t = RF.take(cfg, folder, got.append)
check("a PC takes the newest sound version and says which", t and t["version"] == 1 and got == [RF.pack_path(folder, 1)]
      and RF.in_use(cfg) == 1)
check("... once", RF.take(cfg, folder, got.append) is None and len(got) == 1)
open(pack, "wb").write(b"reader two")
RF.share(folder, pack)
open(RF.pack_path(folder, 2), "wb").write(b"half synced")
check("a version whose pack does not match is skipped: the PC keeps its reader", RF.ready(cfg, folder) is None
      and RF.newest(folder)["version"] == 1)
open(RF.pack_path(folder, 2), "wb").write(b"reader two")
check("once it has synced whole, it is taken", RF.take(cfg, folder, got.append)["version"] == 2 and got[-1] == RF.pack_path(folder, 2))
check("after Put back (Settings), the same version is not taken again", RF.ready(cfg, folder) is None)
open(pack, "wb").write(b"reader three")
check("a newer one is", RF.share(folder, pack)["version"] == 3 and RF.ready(cfg, folder)["version"] == 3)
os.makedirs(os.path.join(folder, "r0009"))
check("a version folder with no manifest is not counted", RF.newest(folder)["version"] == 3)

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
