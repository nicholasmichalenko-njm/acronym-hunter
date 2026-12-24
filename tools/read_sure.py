"""How often the reader is right about a term, by its confidence (4.348.0, HP-B, open item 271): sets acrdoubt.READ_SURE.

Reads the Kestrel pictures (read_pictures.pictures: the pictures in test_samples, and with --hard the same ones darker,
smaller, turned, noisy, blurred and saved poorly) with this checkout's own reader, takes each term-shaped word the reader
made of them with its line's confidence, and calls it right when the Kestrel documents have that word in typed text or
drawn (DRAWN, ground_truth.csv) and wrong when they do not.

python tools/read_sure.py out.json [--hard] [--every N] [--workers N]     --every 8 reads one picture in eight. Prints
a table by confidence, each wrong word, and for each
cutoff how many wrong reads it would hold and how many right ones it would ask about. No network."""
import collections, csv, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import app_gui as A
import read_pictures

TERM = re.compile(r"(?<![A-Za-z0-9])(?=[A-Za-z0-9&/-]*[A-Z][A-Za-z0-9&/-]*[A-Z])[A-Z][A-Za-z0-9&/-]{0,11}[A-Za-z0-9](?![A-Za-z0-9])")
# words that are only in the pictures, looked at one by one (2026-12-24)
DRAWN = set("SPACECRAFT FUNCTIONAL BLOCK DIAGRAM ICD-204 I/F GHz THIS SHOULD NOT BE READ INTEGRATION TEST FLOW ACTION ITEMS "
            "RWA MLI STE GSE EGSE FAT PSR NCR SSO Pre-Ship GSFC-STD-7000 OUTLINED LABEL".split())


def known():
    """The words the Kestrel documents have in typed text or drawn, and the terms ground_truth.csv says are found."""
    out = set(DRAWN)
    for folder, _d, files in os.walk(os.path.join(ROOT, "test_samples")):
        for f in files:
            if f.lower().endswith((".docx", ".pptx", ".xlsx", ".pdf")):
                try:
                    chunks = A.typed_chunks(os.path.join(folder, f))
                except Exception:  # noqa: BLE001  the file made to be unreadable
                    continue
                for _label, text in chunks:
                    out |= set(TERM.findall(text))
    with open(os.path.join(ROOT, "test_samples", "ground_truth.csv"), encoding="utf-8-sig") as f:
        out |= {r["Term"] for r in csv.DictReader(f) if r["Expect"] == "found"}
    return out


def main():
    hard = "--hard" in sys.argv
    n = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    every = int(sys.argv[sys.argv.index("--every") + 1]) if "--every" in sys.argv else 1
    right, pics, t0 = known(), read_pictures.pictures(hard)[::every], time.time()

    def one(p):
        try:
            return p[0], A._ocr_detail(p[1])[1]
        except Exception as e:  # noqa: BLE001
            return p[0], [((0, 0, 0, 0), f"ERROR {type(e).__name__}", 0.0, "error")]
    with ThreadPoolExecutor(n) as pool:
        got = list(pool.map(one, pics))
    rows = [{"picture": name, "term": t, "line": text, "conf": round(float(c), 3), "how": how, "right": t in right}
            for name, readings in got for _b, text, c, how in readings if how != "error" for t in dict.fromkeys(TERM.findall(text))]
    json.dump({"version": A.APP_VERSION, "reader": A.OCR_BACKEND, "keeps": A.ocr_cutoff(), "pictures": len(pics), "rows": rows},
              open(sys.argv[1], "w", encoding="utf-8"), indent=1)
    print(f"{A.OCR_BACKEND}, keeps {A.ocr_cutoff()} and up: {len(pics)} pictures, {len(rows)} terms read, "
          f"{sum(not r['right'] for r in rows)} wrong, {time.time() - t0:.0f} s, {sum(h == 'error' for _n, g in got for *_x, h in g)} not read")
    band = collections.Counter((min(int(r["conf"] * 20), 19), r["right"]) for r in rows)
    for b in range(19, -1, -1):
        if band[b, True] or band[b, False]:
            print(f"  {b * 5:3d} to {b * 5 + 5:3d}   right {band[b, True]:5d}   wrong {band[b, False]:4d}")
    for c in (0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95):
        low = [r for r in rows if r["conf"] < c]
        print(f"  below {c:.2f}: holds {sum(not r['right'] for r in low)} of {sum(not r['right'] for r in rows)} wrong, "
              f"asks about {sum(r['right'] for r in low)} of {sum(r['right'] for r in rows)} right")
    for t, k in collections.Counter((r["term"], r["conf"]) for r in rows if not r["right"]).most_common():
        print("  wrong", t[0], t[1], k)


if __name__ == "__main__":
    main()
