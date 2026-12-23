"""4.306.0 (SF-4), offscreen: Not Marked Yet on Shred's top line counts and steps; Not a Requirement in the menu takes a
sentence out of it, says so beside the page, can be taken back and undone, and never blocks the document. Fictional."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "qt_notconfirmed43030.py"), encoding="utf-8").read()
exec(compile(src[:src.index("import formatread as FT")], __file__, "exec"))      # the same effort, read the same way
import notmarked as NM


def n():
    bar()
    return len(NM.left(pg.R.M, pg.file, RR.Record(w.ws.root), pg.marks))


a = n()
check("the top line counts what nobody marked", a > 3 and pg.not_yet.isVisible() and pg.not_yet.text() == f"Not Marked Yet: {a}", pg.not_yet.text())
pg.not_yet.click(); settle(); one = pg.selected()[0]
check("a click goes to the first", NM.obliges(one) and one["id"] == NM.left(pg.R.M, pg.file)[0]["id"])
pg.not_yet.click(); settle(); two = pg.selected()[0]
check("... and on to the next", two["id"] == NM.left(pg.R.M, pg.file)[1]["id"], (one["id"], two["id"]))
f = bar()
check("the menu offers Not a Requirement on it", f.notreq is not None and f.notreq.text() == "Not a Requirement" and f.options["notreq"].isEnabled())
f.notreq.click(); settle()
check("chosen: one fewer, and the next one opens", n() == a - 1 and pg.not_yet.text() == f"Not Marked Yet: {a - 1}" and pg.selected()[0]["id"] not in (one["id"], two["id"]))
check("... kept on the piece, with no decision and no row of the matrix", NM.is_not(pg.R.M, item(two["id"])) and not item(two["id"]).get("decision"))
from skqt import typechips as TC
pg.sg = dict(pg.sg or {}); pg.sg[two["id"]] = {"cat": "L", "state": "shown"}; pg.restyle(); settle()
labs = [x.text() for x in pg.view.scene().items() if hasattr(x, "text") and callable(x.text)]
check("... it says so beside the page, and is suggested nothing", "not a requirement" in labs and TC.suggested(pg, item(two["id"])) == "", labs[:20])
pg.select(two["id"]); settle(); f = bar()
check("... and in the menu", "Not a Requirement" in f.marked.text() and f.options["notreq"].isChecked() and f.notreq.text() == "Take the Mark Off")
f.notreq.click(); settle()
check("taken back: it is counted again", n() == a)
pg.select(two["id"]); settle(); SM.pick(pg, "notreq"); settle(); assert n() == a - 1
pg.do_undo(); settle()
check("Undo brings it back too", n() == a, n())
pg.select(one["id"]); settle(); SM.pick(pg, "instruction"); settle()
check("a mark takes a sentence out of the count", n() < a and not NM.is_not(pg.R.M, item(one["id"])))
k = n(); pg.select(one["id"]); settle(); SM.pick(pg, "notreq"); settle()
check("a marked requirement is not turned into one by a slip", CM.kinds_of(item(one["id"])) and n() == k)
from skqt import comppass as CP
before = n()
for it in list(NM.left(pg.R.M, pg.file)):
    CM.not_needed(pg.R.M, it)
bar()
check("none left: it says so", pg.not_yet.text() == "Everything is marked" and not pg.not_yet.isEnabled(), pg.not_yet.text())
w.go("matrix"); settle()
print(f"QT NOT MARKED {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1)
