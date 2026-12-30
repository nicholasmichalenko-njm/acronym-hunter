"""4.373.0 (PR-3): the pictures scoreboard counts each type's words and signs, and a type under its floor stops the release."""
import json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
os.environ.setdefault("AH_TEST", "1")
import picscore as PC          # noqa: E402  tools/picscore.py
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("ok  " if ok else "FAIL", name, "" if ok else f" ({info})")


d = tempfile.mkdtemp()
with open(os.path.join(d, "key.json"), "w", encoding="utf-8") as f:
    json.dump({"a.png": {"type": "clean", "words": ["FEED LINE", "±0.05 LINE"]}, "b.png": {"type": "low", "words": ["VALVE"]}}, f)
for n in ("a.png", "b.png"):
    open(os.path.join(d, n), "wb").write(n.encode())
got = PC.score(read=lambda b: "LINE ±0.05 mm" if b == b"a.png" else "", folder=d)
check("each different word counts once", (got["clean"]["words"], got["clean"]["of"]) == (2, 3), got)
check("words with a sign are counted apart", (got["clean"]["signs"], got["clean"]["signs_of"]) == (1, 1), got)
check("the words missed are listed", got["clean"]["missed"] == ["FEED"] and got["low"]["missed"] == ["VALVE"], got)
check("at the floor passes", PC.below(got, {"types": {"clean": {"words": 2, "signs": 1}}}) == [])
bad = PC.below(got, {"types": {"clean": {"words": 3, "signs": 1}, "dark": {"words": 1}}})
check("a type under its floor, or not read, is said", len(bad) == 2 and "clean" in bad[0] and "dark" in bad[1], bad)

key = json.load(open(os.path.join(PC.SET, "key.json"), encoding="utf-8"))
floor = json.load(open(PC.FLOOR, encoding="utf-8"))
check("every type in the set has a floor", {k["type"] for k in key.values()} == set(floor["types"]), floor)
check("every picture in the key is there", all(os.path.isfile(os.path.join(PC.SET, n)) for n in key))
check("the release's reading check runs the scoreboard", "PICTURES.main(floor=True)" in open(os.path.join(ROOT, "tools", "evaluate.py"), encoding="utf-8").read())
print(f"PICSCORE {sum(checks)} of {len(checks)} passed" if all(checks) else f"PICSCORE FAIL {sum(checks)} of {len(checks)}")
sys.exit(0 if all(checks) else 1)
