"""Make Graphics Review's golden set for its current formats (GR1): tests/golden/graphicsreview/<format>/ holds one
effort's folder (review.json and its pictures, fictional Kestrel pictures from test_samples/review), a Review Pack of
it, and review_expect.json, what both must hold. Run once when formats.py's "review file" or "review pack" goes up;
never change a saved set. tests/test_graphicsreview_golden.py opens every set."""
import json, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import grjoin as J
import grmodel as M
import grstore


def make():
    out = os.path.join(ROOT, "tests", "golden", "graphicsreview", str(M.FORMAT))
    if os.path.exists(out):
        sys.exit(out + " exists: a saved set is never changed.")
    tmp = tempfile.mkdtemp()
    s = grstore.Store(os.path.join(tmp, "home"))
    eid = s.current()
    s.rename_effort(eid, "Kestrel Flight Test")
    st = s.load(eid)
    M.add_person(st, "Avery Kestrel"); M.add_person(st, "Jordan Pike", "Designer")
    pics = os.path.join(ROOT, "test_samples", "review")
    f1 = s.take_picture(eid, os.path.join(pics, "Kestrel_Figure_1_Flight_Path.png"))
    f2 = s.take_picture(eid, os.path.join(pics, "Kestrel_Figure_1_Flight_Path_v2.png"))
    f3 = s.take_picture(eid, os.path.join(pics, "Kestrel_Figure_2_Ground_Station.jpg"))
    a = M.add_picture(st, f1["name"], f1["file"], f1["w"], f1["h"], "Avery Kestrel")
    b = M.add_picture(st, f3["name"], f3["file"], f3["w"], f3["h"], "Avery Kestrel")
    box = M.add_mark(st, a, 1, "box", [40, 40, 120, 80], "Avery Kestrel", "Use the 2026 logo.")
    M.add_mark(st, a, 1, "pin", [300, 200], "Avery Kestrel", "Check this label.")
    if M.FORMAT >= 4:                             # format 4: two threads checked on v2
        yes = M.add_mark(st, a, 1, "pin", [340, 220], "Avery Kestrel", "Spell out the site.")
        no = M.add_mark(st, a, 1, "pin", [380, 240], "Avery Kestrel", "Move the arrow.")
    M.add_comment(st, a, 1, box, "Jordan Pike", "Done in v2.")
    M.resolve(st, a, 1, box, "Jordan Pike")
    M.decide(st, a, 1, "Avery Kestrel", M.NOT_APPROVED)
    M.add_version(st, a, f2["name"], f2["file"], f2["w"], f2["h"], "Jordan Pike")
    if M.FORMAT >= 4:
        J.answer(st, a, yes, "Avery Kestrel", True)
        J.answer(st, a, no, "Avery Kestrel", False)
        M.add_comment(st, a, 1, no, "Jordan Pike", "It moves in v3.")
        J.set_printed(st, a, "half")
    t = M.add_mark(st, a, 2, "replace", [100, 300, 160, 30], "Avery Kestrel", "Wrong word.", "Ground segment")
    M.add_mark(st, a, 2, "text", [400, 300, 200, 40], "Avery Kestrel", "", "Move up", {"size": 20, "italic": True})
    if "scribble" in M.KINDS:                     # format 3: a freehand line
        M.add_mark(st, a, 2, "scribble", [520, 120, 540, 104, 566, 112, 590, 98, 612, 118], "Avery Kestrel",
                   "Circle the antenna like this.")
    M.decide(st, a, 2, "Avery Kestrel", M.WITH_CHANGES)
    M.decide(st, b, 1, "Jordan Pike", M.APPROVED_AS_IS)
    s.save(eid, st)
    os.makedirs(out)
    shutil.copytree(s.folder(eid), os.path.join(out, "effort"))
    s.export_pack(eid, "Avery Kestrel", os.path.join(out, "Kestrel Flight Test - Review Pack.skrpack"))
    expect = {"effort": "Kestrel Flight Test", "pictures": [p["name"] for p in st["pics"]],
              "versions": [[v["n"] for v in p["versions"]] for p in st["pics"]],
              "marks": [[len(v["marks"]) for v in p["versions"]] for p in st["pics"]],
              "kinds": sorted({m["kind"] for p in st["pics"] for v in p["versions"] for m in v["marks"]}),
              "decisions": [[v["decisions"] for v in p["versions"]] for p in st["pics"]],
              "comments": sorted(c["text"] for p in st["pics"] for v in p["versions"] for m in v["marks"]
                                 for c in m["comments"]),
              "resolved": sum(M.is_resolved(m) for p in st["pics"] for v in p["versions"] for m in v["marks"]),
              "answers": sorted([a["by"], a["fixed"]] for p in st["pics"] for v in p["versions"] for m in v["marks"]
                                for a in m.get("answers", [])),
              "open": [J.open_in(p) for p in st["pics"]], "printed": [J.printed(p) for p in st["pics"]], "replace_text": "Ground segment", "people": {"Avery Kestrel": "Author",
                                                                          "Jordan Pike": "Designer"}}
    json.dump(expect, open(os.path.join(out, "review_expect.json"), "w", encoding="utf-8"), indent=1)
    shutil.rmtree(tmp)
    print("made", out, t)


if __name__ == "__main__":
    make()
