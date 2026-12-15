"""GR1 (Stationkeeper Review, open item 162): the review file and what a review holds. Pictures (PNG and JPEG only) in a
list; versions of each; marks drawn on a version, each with the name of who drew it; only that person may move, change
or delete it, anyone may duplicate it; a version with a newer one above it is read only; each person's decision on a
version, the version's result the strictest; the next version ticks the earlier one's marks Fixed or Not fixed; undo;
the .skreview file (a zip of review.json and the pictures) saved and opened with nothing lost. Fictional pictures only
(made here, Kestrel)."""
import io, json, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from PIL import Image
import skreviewfile as RF
import formats as F

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def raises(fn, kind):
    try:
        fn()
    except kind:
        return True
    except Exception:
        return False
    return False


tmp = tempfile.mkdtemp()


def picture(name, color, fmt="PNG", size=(320, 200)):
    p = os.path.join(tmp, name)
    Image.new("RGB", size, color).save(p, fmt)
    return p


A, D = "Avery Kestrel", "Dana Wren"
r = RF.Review()
p1 = r.add_picture(picture("Kestrel_Figure_1.png", (30, 90, 160)), A)
p2 = r.add_picture(picture("Kestrel_Figure_2.jpg", (200, 120, 40), "JPEG"), A)
check("a PNG and a JPEG are taken, each as v1 with its name", [p["name"] for p in r.pictures] == ["Kestrel_Figure_1.png", "Kestrel_Figure_2.jpg"]
      and r.newest(p1["id"])["n"] == 1 and r.newest(p1["id"])["added_by"] == A, r.pictures)
txt = os.path.join(tmp, "notes.png"); open(txt, "w").write("not a picture")
check("a file that is not a PNG or JPEG is refused, whatever its name", raises(lambda: r.add_picture(txt, A), RF.NotAPicture))
check("the picture's size is read from the file", r.newest(p1["id"])["size"] == [320, 200], r.newest(p1["id"]))

m1 = r.add_mark(p1["id"], 1, "box", [10, 10, 100, 50], A, note="Make the title larger")
m2 = r.add_mark(p1["id"], 1, "arrow", [20, 20, 200, 120], A)
m3 = r.add_mark(p1["id"], 1, "text", [40, 60, 120, 30], A, text="Wrong year")
check("marks are numbered on their version and carry who drew them and when", [m["no"] for m in (m1, m2, m3)] == [1, 2, 3]
      and m1["by"] == A and m1["at"] and m1["note"] == "Make the title larger" and m3["text"] == "Wrong year", m1)
check("the six kinds are known", set(RF.KINDS) == {"box", "circle", "arrow", "highlight", "text"} and RF.TOOLS[0] == "select", RF.KINDS)
check("an unknown kind is refused", raises(lambda: r.add_mark(p1["id"], 1, "star", [0, 0, 1, 1], A), ValueError))

r.move_mark(p1["id"], 1, m1["id"], 5, -3, A)
check("the one who drew a mark moves it", r.mark(p1["id"], 1, m1["id"])["geom"] == [15, 7, 100, 50])
r.set_geom(p1["id"], 1, m1["id"], [15, 7, 140, 70], A)
check("... and resizes it", r.mark(p1["id"], 1, m1["id"])["geom"] == [15, 7, 140, 70])
check("someone else cannot move it", raises(lambda: r.move_mark(p1["id"], 1, m1["id"], 1, 1, D), RF.NotYours))
check("... nor change its note", raises(lambda: r.set_note(p1["id"], 1, m1["id"], "x", D), RF.NotYours))
check("... nor delete it", raises(lambda: r.delete_mark(p1["id"], 1, m1["id"], D), RF.NotYours))
dup = r.duplicate_mark(p1["id"], 1, m1["id"], D)
check("anyone may duplicate a mark; the copy is theirs, a little offset, with the next number",
      dup["by"] == D and dup["no"] == 4 and dup["geom"][:2] == [35, 27] and dup["note"] == "Make the title larger" and dup["kind"] == "box", dup)
r.set_note(p1["id"], 1, dup["id"], "And bolder", D)
r.delete_mark(p1["id"], 1, m2["id"], A)
check("the one who drew a mark deletes it", [m["no"] for m in r.newest(p1["id"])["marks"]] == [1, 3, 4])

check("there is no decision yet", r.result(p1["id"], 1) is None)
r.decide(p1["id"], 1, A, "Approved with changes")
r.decide(p1["id"], 1, D, "Changes required")
check("each person's decision is kept; the result is the strictest", r.result(p1["id"], 1) == "Changes required"
      and len(r.newest(p1["id"])["decisions"]) == 2)
r.decide(p1["id"], 1, D, "Approved as is")
check("a person deciding again replaces their own decision", r.result(p1["id"], 1) == "Approved with changes"
      and len(r.newest(p1["id"])["decisions"]) == 2)
check("the four decisions, strictest first", RF.DECISIONS == ["Not approved", "Changes required", "Approved with changes", "Approved as is"])
check("an unknown decision is refused", raises(lambda: r.decide(p1["id"], 1, A, "Fine"), ValueError))

r.add_version(p1["id"], picture("Kestrel_Figure_1_v2.png", (40, 100, 170)), D)
v2 = r.newest(p1["id"])
check("Add version makes v2 by its adder; v1 is now read only", v2["n"] == 2 and v2["added_by"] == D and r.read_only(p1["id"], 1)
      and not r.read_only(p1["id"], 2))
check("on a read-only version no mark can be drawn, moved or decided",
      raises(lambda: r.add_mark(p1["id"], 1, "box", [0, 0, 5, 5], A), RF.ReadOnly)
      and raises(lambda: r.move_mark(p1["id"], 1, m1["id"], 1, 1, A), RF.ReadOnly)
      and raises(lambda: r.decide(p1["id"], 1, A, "Approved as is"), RF.ReadOnly))
check("v2 lists v1's marks to tick", [m["no"] for m in r.earlier_marks(p1["id"], 2)] == [1, 3, 4] and r.earlier_marks(p1["id"], 1) == [])
r.tick(p1["id"], 2, m1["id"], "Fixed", A)
r.tick(p1["id"], 2, m3["id"], "Not fixed", A)
check("a v1 mark is ticked Fixed or Not fixed on v2, with who ticked it", r.ticked(p1["id"], 2, m1["id"])["state"] == "Fixed"
      and r.ticked(p1["id"], 2, m3["id"])["by"] == A and r.ticked(p1["id"], 2, dup["id"]) is None)
r.tick(p1["id"], 2, m3["id"], None, A)
check("a tick can be taken off", r.ticked(p1["id"], 2, m3["id"]) is None)
check("a mark of another picture cannot be ticked", raises(lambda: r.tick(p1["id"], 2, "nope", "Fixed", A), KeyError))
r.decide(p1["id"], 2, A, "Approved as is")
check("the strip: every version with its result, who and when", [(s["n"], s["result"]) for s in r.strip(p1["id"])]
      == [(1, "Approved with changes"), (2, "Approved as is")] and r.strip(p1["id"])[1]["decisions"][0]["by"] == A, r.strip(p1["id"]))

before = json.dumps(r.data, sort_keys=True)
r.undo_point()
r.add_mark(p1["id"], 2, "circle", [5, 5, 30, 30], A)
r.undo_point()
r.move_mark(p1["id"], 2, r.newest(p1["id"])["marks"][0]["id"], 3, 3, A)
r.undo()
check("undo takes back the last change", r.newest(p1["id"])["marks"][0]["geom"] == [5, 5, 30, 30])
r.undo()
check("... and the one before it", json.dumps(r.data, sort_keys=True) == before)
check("with nothing left to undo, undo says so", r.undo() is False)

mp2 = r.add_mark(p2["id"], 1, "highlight", [10, 10, 60, 20], A)
path = os.path.join(tmp, "Kestrel Figures.skreview")
r.save(path)
z = zipfile.ZipFile(path)
names = sorted(z.namelist())
doc = json.loads(z.read("review.json"))
check("the file is a zip of review.json and the pictures", names[0].startswith("pictures/") and "review.json" in names
      and len([n for n in names if n.startswith("pictures/")]) == 3, names)
check("it carries format 1, the one before formats.py's review file 2 (Graphics Review reads it as an effort)",
      doc["format"] == RF.FORMAT == 1 == F.number("review file") - 1, doc.get("format"))
z.close()
back = RF.load(path)
check("it opens with everything kept", json.dumps(back.data, sort_keys=True) == json.dumps(r.data, sort_keys=True))
im = Image.open(io.BytesIO(back.picture_bytes(p1["id"], 2)))
check("each version's picture comes back as it was", im.size == (320, 200) and im.getpixel((5, 5)) == (40, 100, 170))
check("a reopened review's marks still belong to who drew them", raises(lambda: back.delete_mark(p2["id"], 1, mp2["id"], D), RF.NotYours))

newer = os.path.join(tmp, "newer.skreview")
with zipfile.ZipFile(path) as zi, zipfile.ZipFile(newer, "w") as zo:
    for n in zi.namelist():
        data = zi.read(n)
        if n == "review.json":
            d = json.loads(data); d["format"] = RF.FORMAT + 1; d["later_key"] = 1; data = json.dumps(d).encode()
        zo.writestr(n, data)
nb = RF.load(newer)
check("a file from a newer version opens with what it can and says so", nb.newer and len(nb.pictures) == 2)
bad = os.path.join(tmp, "bad.skreview"); open(bad, "wb").write(b"not a zip")
check("a file that is not a review file is refused plainly", raises(lambda: RF.load(bad), RF.NotAReview))
evil = os.path.join(tmp, "evil.skreview")
with zipfile.ZipFile(path) as zi, zipfile.ZipFile(evil, "w") as zo:
    d = json.loads(zi.read("review.json")); d["pictures"][0]["versions"][0]["file"] = "../../outside.png"
    zo.writestr("review.json", json.dumps(d))
check("a picture path outside pictures/ is refused", raises(lambda: RF.load(evil), RF.NotAReview))

home = os.path.join(tmp, "home")
os.environ["SK_REVIEW_HOME"] = home
check("the name starts as the Windows sign-in name", RF.my_name() == RF.signin_name() and RF.my_name())
RF.set_my_name("Dana Wren")
check("a changed name is kept on this PC", RF.my_name() == "Dana Wren" and json.load(open(os.path.join(home, "settings.json")))["format"]
      == RF.SETTINGS_FORMAT == F.number("review settings") - 1)
check("a blank name is refused", raises(lambda: RF.set_my_name("  "), ValueError))

n = sum(checks)
print(f"REVIEW FILE {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
