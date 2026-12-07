"""TR3 (4.164.0): where the reader trainer is installed. A built Stationkeeper finds StationkeeperTraining.exe beside it
or in a folder beside its own (the newest first); from the source, skqt_training.py; nowhere, None. Teach the reader...
starts it with --learn-efforts. Without windows."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import trainerlink as TL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


tmp = tempfile.mkdtemp()
app = os.path.join(tmp, "Stationkeeper_US_4.164.0"); os.makedirs(app)
check("a built Stationkeeper with no trainer near it: none", TL.command(app, frozen=True) is None)
old = os.path.join(tmp, "Stationkeeper_US_Training_4.150.0"); os.makedirs(old); open(os.path.join(old, TL.EXE), "w").close()
time.sleep(0.05)
new = os.path.join(tmp, "Stationkeeper_US_Training_4.164.0"); os.makedirs(new); open(os.path.join(new, TL.EXE), "w").close()
os.utime(os.path.join(old, TL.EXE), (1, 1))
check("a trainer unzipped beside it: the newest", TL.command(app, frozen=True) == [os.path.join(new, TL.EXE)], TL.command(app, frozen=True))
open(os.path.join(app, TL.EXE), "w").close()
check("one in its own folder comes first", TL.command(app, frozen=True) == [os.path.join(app, TL.EXE)])
root = os.path.dirname(HERE)
check("from the source: skqt_training.py", TL.command(root, frozen=False) == [sys.executable, os.path.join(root, "skqt_training.py")])
check("... and none where it is not", TL.command(tmp, frozen=False) is None)
got = []
TL.start(["x.exe"], popen=lambda cmd, **k: got.append(cmd))
check("Teach the reader... starts it with --learn-efforts", got == [["x.exe", "--learn-efforts"]])

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
