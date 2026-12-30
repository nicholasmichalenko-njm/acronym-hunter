"""The pictures scoreboard (4.373.0, PR-3): the words, and the words with a sign, the scan's own two readers get right on each
type of picture in test_samples/pictures (made by tools/make_picture_fixtures.py). Fictional.
    python tools/picscore.py            the table
    python tools/picscore.py --floor    exit 1 when a type reads worse than tools/picture_floor.json (tools/evaluate.py
                                        --floor runs it, so a release cannot ship a worse picture reader)
Needs the real readers (Tesseract and docTR). Rules only (No AI); nothing leaves the PC."""
import json, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
SET, FLOOR = os.path.join(ROOT, "test_samples", "pictures"), os.path.join(ROOT, "tools", "picture_floor.json")


def _plain(s):
    return s.replace("−", "-").replace("–", "-").replace("’", "'")


def score(read=None, folder=SET):
    """{type: {"words", "of", "signs", "signs_of", "seconds", "named"}}: each different word once, as it is written."""
    import app_gui as A
    import symbolread as SR
    out = {}
    with open(os.path.join(folder, "key.json"), encoding="utf-8") as f:
        key = json.load(f)
    for name, k in key.items():
        with open(os.path.join(folder, name), "rb") as f:
            data = f.read()
        t = time.time()
        got = set(_plain((read or A._ocr_raw)(data)).split())
        want = {w for ln in k["words"] for w in _plain(ln).split()}
        signs = {w for w in want if SR.has(w)}
        out[k["type"]] = {"words": len(want & got), "of": len(want), "signs": len(signs & got), "signs_of": len(signs), "seconds": round(time.time() - t, 1),
                          "missed": sorted(want - got)}
    return out


def below(got, floor):
    out = []
    for kind, fl in floor["types"].items():
        g = got.get(kind)
        if g is None:
            out.append(f"{kind}: not read")
            continue
        for what in ("words", "signs"):
            if g[what] < fl.get(what, 0):
                out.append(f"{kind}: {g[what]} {'words' if what == 'words' else 'words with a sign'}, below the floor of {fl[what]}")
    return out


def main(floor=False):
    got = score()
    print(f"\n{'Picture':<28}{'Words':>12}{'With a sign':>14}{'Seconds':>10}")
    for kind, g in got.items():
        said = f"{g['words']} of {g['of']}"
        print(f"{kind:<28}{said:>12}{str(g['signs']) + ' of ' + str(g['signs_of']):>14}{g['seconds']:>10}")
        if "--missed" in sys.argv:
            print("    missed: " + " ".join(g["missed"]))
    if not floor:
        return 0
    with open(FLOOR, encoding="utf-8") as f:
        worse = below(got, json.load(f))
    print("PICTURES_BELOW_FLOOR: " + "; ".join(worse) if worse else "PICTURES_FLOOR_OK")
    return 1 if worse else 0


if __name__ == "__main__":
    sys.exit(main("--floor" in sys.argv))
