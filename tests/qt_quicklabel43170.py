"""4.317.0 offscreen: the Quick Bar says how the find is labeled, moves, and opens to every choice (his words 2026-12-23
11:45 MT: "the tools that appear near the find dont clearly allow the user to see if the find is labeled as not text,
exclusion for the effrot or for everything. That menu needs to also be moveable and I think it needs to allow all the tools
in it maybe in an expandable menu"). A term on an exclusion list no longer reads "Added to effort list", on the bar, the
Decision Card or the page. Fictional (the Kestrel set) and invented terms."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
_setup = open(os.path.join(HERE, "qt_quickbar42920.py"), encoding="utf-8").read().split("from skqt import cardmin as CM")[0]
exec(compile(_setup, os.path.join(HERE, "qt_quickbar42920.py"), "exec"))      # the same window, effort and scan
from skqt import cardclear as CC, cardmin as CM, findlabel as FL, notwhy as NW, quickmore as QM
import acrpages as AG
import acrskip as SK


def pump(n=8):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def bar_on():
    return getattr(op, "quick", None) is not None and op.quick.isVisible()


def at_term(t):
    """The first find of t picked, whatever it is decided as."""
    i = next((i for i, x in enumerate(op.items) if x["term"] == t and not x.get("behind")), None)
    if i is None:
        return None
    op.select([i]); pump()
    return i


def drag(w_, by):
    c = w_.rect().center()
    mouse(w_, QEvent.MouseButtonPress, c)
    mouse(w_, QEvent.MouseMove, c + QPoint(by[0] // 2, by[1] // 2)); mouse(w_, QEvent.MouseMove, c + QPoint(by[0] // 2, by[1] // 2))
    mouse(w_, QEvent.MouseButtonRelease, w_.rect().center(), Qt.NoButton)
    pump()


MG.set_size(None); MG.set_free(None); QB.set_chosen(None); QB.set_free(None); QM.set_open(False)
show(text_key); CM.minimize(op)
finds = open_finds()
names = list(dict.fromkeys(op.items[i]["term"] for i in finds if sum(y["term"] == op.items[i]["term"] for y in op.items) == 1))
names = [t for t in names if "-" not in t and t.isalpha() and t.isupper()]
names = [t for t in names if at_term(t) is not None and op.bar.kind == "decide"]        # not one inside a longer term
check("enough finds to try each label", len(names) >= 8, names)

# ---- to decide, then each label
at_term(names[0])
check("a find to decide says so", bar_on() and op.quick.chip.text() == "To decide", getattr(op.quick, "chip", None) and op.quick.chip.text())
check("... and no button is marked as its label", not [k for k, b in op.quick.btns.items() if b.property("now")])

cases = [("effort", "Not a term: this effort", "not"), ("ordinary", "Ordinary word: every effort", "third"),
         ("excl_every", "Excluded: every effort", None)]
for t, (key, words, button) in zip(names[1:], cases):
    at_term(t)
    op.bar.why[key].click(); pump(20)
    check(f"{key}: it leaves the page like a Not a term find", not [i for i, x in enumerate(op.items) if x["term"] == t and op.visible(i)],
          s.results.get(t))
    op.set_show_not(True); pump()
    i = at_term(t)
    check(f"{key}: Show Not a Term brings it back, gray", i is not None and op.visible(i) and op.kind(op.items[i]) == "not", i)
    check(f"{key}: the bar says {words}", bar_on() and op.quick.chip.text() == words, op.quick.chip.text())
    if button:
        check(f"{key}: ... and its button is marked", [k for k, b in op.quick.btns.items() if b.property("now")] == [button])
    check(f"{key}: ... its choice on the Decision Card is marked too", [k for k, b in op.bar.why.items() if b.now] == [key])
    said = DD.state_line(op, t, {})
    check(f"{key}: the Decision Card never says it was added to the effort list", "added to effort list" not in said.lower(), said)
    if key != "effort":
        check(f"{key}: ... it says which list", said.startswith(words), said)
        check(f"{key}: Fix to it does not say it is in the effort list", "effort list" not in __import__("skqt.acrdecide", fromlist=["x"]).already(s, t),
              __import__("skqt.acrdecide", fromlist=["x"]).already(s, t))
    op.set_show_not(False); pump()
    check(f"{key}: ... and it goes again when the tick is off", not [i for i, x in enumerate(op.items) if x["term"] == t and op.visible(i)])

# ---- this page only, this document
for t, key, words in ((names[8], "here", "Not a term: this page"), (names[9], "doc", "Not a term: this document")):
    at_term(t); n_all = op.left_here(); op.bar.why[key].click(); pump(20)
    left = op.left_here()
    check(f"{key}: gone from the page", not [x for x in op.items if x["term"] == t] and left < n_all, (n_all, left))
    op.set_show_not(True); i = at_term(t)
    check(f"{key}: Show Not a Term shows it gray, with its label", i is not None and op.kind(op.items[i]) == "not" and op.quick.chip.text() == words, i is not None and op.quick.chip.text())
    check(f"{key}: ... and it is still not counted", op.left_here() == left, op.left_here())
    op.set_show_not(False); op.set_show_not(True); at_term(names[0]); op.set_show_not(False)
    check(f"{key}: the find picked stays picked when the tick goes off", [op.items[k]["term"] for k in op.sel] == [names[0]] and op.bar.terms == [names[0]], op.sel)
    op.set_show_not(True); at_term(t)
    op.quick.back.click(); pump(20); op.set_show_not(False)
    check(f"{key}: Bring It Back", op.left_here() == n_all and t not in s.ws.instance_excludes(), (op.left_here(), s.ws.instance_excludes()))

# ---- the effort's own list
import exclusionlists as XL
from skqt import exclask as XA
real_book, real_where = XL.effort_book, XL.where_left_out
t = names[4]; d = s.results[t]; was = dict(d)
d.update(known=True, excluded_here="Acronyms", status=SK.HERE)
XL.where_left_out = lambda term, session=None: ("effort", "Acronyms") if term == t else real_where(term, session)
op.set_show_not(True); at_term(t)
check("on this effort's list: the bar says Excluded: this effort", op.quick.chip.text() == "Excluded: this effort", op.quick.chip.text())
op.set_show_not(False)
XL.where_left_out = real_where; d.clear(); d.update(was); op.redraw()

# ---- a term in the effort list keeps its box and says so
at_term(names[5]); op.quick.btns["add"].click(); pump(20)
i = at_term(names[5])
check("added: still boxed, and the bar says it", op.visible(i) and op.quick.chip.text() == "On the effort list", op.quick.chip.text())

# ---- More: every choice, in place
at_term(names[0]); q = op.quick
was_at = q.pos()
check("closed: no choices shown", not q.panel.isVisible() and q.more.text().startswith("More"))
q.more.click(); pump(); q = op.quick
check("More opens in place: the buttons stay where they were", q.panel.isVisible() and q.pos() == was_at, (was_at, q.pos()))
f = op.bar
want = [b.icon_key for r in (f.big_row, f.here_row, f.never_row, f.change_row) for b in r.tiles]
check("... with every choice of the Decision Card, in its order", [b.icon_key for b in q.panel.tiles] == want, [b.icon_key for b in q.panel.tiles])
check("... greyed where the card greys them", [b.isEnabled() for b in q.panel.tiles] == [b.isEnabled() for r in (f.big_row, f.here_row, f.never_row, f.change_row) for b in r.tiles])
check("... and Author Review, and Meaning and Type", {"review", "meaning"} <= set(q.panel.foot), list(q.panel.foot))
def clear_of_find():
    return not op.quick.geometry().intersects(QB._rect(op).translated(MG.host(op).viewport().geometry().topLeft()))
inside = lambda: MG.host(op).viewport().geometry().contains(op.quick.geometry())      # noqa: E731
check("... inside the page and off its find", inside() and clear_of_find(), (op.quick.geometry(), QB._rect(op)))
at_term(names[6])
check("it stays open at the next find", op.quick.panel.isVisible() and op.quick.more.text().startswith("Less") and inside() and clear_of_find())
tile = next(b for b in op.quick.panel.tiles if b.icon_key == "effort"); t = op.bar.terms[0]
tile.click(); pump(20)
check("a choice under More does what the card's does", s.results[t].get("effort") == "Not a term", s.results[t].get("effort"))
op.undo_last(); pump()
check("... and Undo takes it back", AG.state_of(s.results[t]) == "decide")
op.set_show_not(True); at_term(names[2])
check("the label's choice is marked under More", [b.icon_key for b in op.quick.panel.tiles if b.now] == ["ordinary"], [b.icon_key for b in op.quick.panel.tiles if b.now])
check("... and Take Off is there for a term on a list", "off" in op.quick.panel.foot, list(op.quick.panel.foot))
op.quick.panel.foot["off"].click(); pump(20)
check("... which takes it off", not SK.is_skipped(s.results.get(names[2])), s.results.get(names[2]))
op.set_show_not(False)
at_term(names[0]); op.quick.panel.foot["meaning"].click(); pump()
check("Meaning and Type opens the Decision Card for this find", op.bar.isVisible() and not bar_on())
at_term(names[0]); op.quick.more.click(); pump()
check("Less closes it", not op.quick.panel.isVisible() and op.quick.height() < 100)

# ---- moved
at_term(names[0]); q = op.quick
check("beside its find: no Back to the Find", not q.home.isVisible())
start = q.pos()
drag(q.grip, (-120, 200)); q = op.quick
moved = q.pos()
check("the grip drags it", moved != start and q.isVisible(), (start, moved))
check("... it says it can go back", q.home.isVisible())
for n in (names[6], names[5], names[7]):
    at_term(n)
    check(f"it stays there at the next find ({n})", bar_on() and op.quick.pos() == moved, (moved, op.quick.pos()))
q = op.quick; q.more.click(); pump()
check("More keeps it inside the page", inside(), op.quick.geometry())
op.quick.more.click(); pump()
check("... and Less puts it back where he put it", op.quick.pos() == moved, (moved, op.quick.pos()))
QB._AT.clear(); QB._rebuild(op); pump()                    # read from the settings again, as at a start
check("kept on this PC", QB.free_at() is not None and op.quick.pos() == moved)
op.quick.home.click(); pump()
check("Back to the Find: beside its find again", QB.free_at() is None and op.quick.pos() != moved and not op.quick.home.isVisible())

# ---- a bar he put over the find: the page moves the find clear of it when it can
show(PKEY); pics = open_finds(); pump()
if pics:
    pick(pics[0]); pump()
    r = QB._rect(op).translated(MG.host(op).viewport().geometry().topLeft())
    QB.set_free((r.left() - 20, r.top() - 10)); QB.place(op); op.into_view(op.sel[0]); pump(60)
    check("a picture: the page slides the find out from under a moved bar", clear_of_find(), (op.quick.geometry(), QB._rect(op)))
    QB.set_free(None)

    x = op.items[pics[0]]; op.session.results[x["term"]]["effort"] = "Not a term"; op.show_term(x["term"]); pump()
    from PySide6.QtGui import QColor
    ring = [r for r in op._drawn if r.pen().color() == QColor("#D6008F")]
    check("a left-out find picked from the Term List has its box, though the tick is off", op.sel and len(ring) == 1, (op.sel, len(ring)))
    del op.session.results[x["term"]]["effort"]; op.redraw(); show(PKEY)

# ---- Not text on a picture
from skqt import acrpart
pick(pics[0]); t = op.bar.terms[0]
if op.bar.why["nottext"].isEnabled():
    import branding, effortrec                             # training samples are kept only for an effort at most CUI
    branding.set_identity(effortrec.Record(w.ws.root), sensitivity="CUI"); w.apply_marking(); pump()
    op.bar.why["nottext"].click(); pump(20)
    op.set_show_not(True); at_term(t)
    check("Not text: the bar says so, even for a read with doubt", bar_on() and op.quick.chip.text().startswith("Not text"),
          (op.bar and op.bar.kind, op.quick and op.quick.chip.text()))
    check("Not text: every choice waits for Bring It Back", not op.bar.main.isEnabled() and not [k for k, b in op.bar.why.items() if b.isEnabled()]
          and op.quick.back.isVisible() and not op.quick.btns["add"].isEnabled())
    check("... it is not counted to decide", op.kind(op.items[op.sel[0]]) == "not")
    import notext as NT
    on_list = [r[0] for r in NT.rows()]
    op.quick.back.click(); pump(20)
    d = s.results[t]
    check("Bring It Back: to decide again, off the Not text list", AG.state_of(d) == "decide" and d["locations"] and t not in [r[0] for r in NT.rows()], (d, on_list))
    op.undo_last(); pump()
    check("... and Undo leaves it Not text", AG.state_of(s.results[t]) == "not" and [r[0] for r in NT.rows()] == on_list, NT.rows())
    # a reading another tool put on the list stays there, and the line says so; ours comes back on Undo exactly as it was
    import app_gui as A
    said = []; real_decided = op.decided
    op.decided = lambda *a, **k: (said.append(k.get("line", "")), real_decided(*a, **k))[1]
    ours = [r for r in NT.rows() if r[0] == t]
    ours[0][1] = NT.NOTE + " 2026-01-02, kept"
    A.write_ocr_ignore_rows([r for r in NT.rows() if r[0] != t] + ours); before = NT.rows()
    import efftrain as ET
    import workspace as W
    root = ET._root(s); kept = ET.load(root)
    mine = [x for x in kept if x["read"] == t and x["kind"] == "not text"]
    check("the Not text find has its training sample", len(mine) == 1, kept)
    mine[0].update(when="2026-01-02T03:04:05", level="kept"); W.write_json(ET.path_of(root), {"format": ET.FORMAT, "samples": kept})
    at_term(t); op.quick.back.click(); pump(20)
    check("Bring It Back takes the sample out", mine[0] not in ET.load(root))
    op.undo_last(); pump()
    check("Undo puts the training sample back as it was", mine[0] in ET.load(root) and os.path.isfile(os.path.join(root, mine[0]["crop"])), (mine, ET.load(root)))
    check("Undo puts the list's own row back, note and all", NT.rows() == before, (before, NT.rows()))
    A.write_ocr_ignore_rows([[t, "Stationkeeper Training"]])
    at_term(t); op.quick.back.click(); pump(20)
    check("another tool's row stays on the list", NT.rows() == [[t, "Stationkeeper Training"]], NT.rows())
    check("... and the line says so", "still on this PC" in said[-1], said)
    op.undo_last(); pump(); A.write_ocr_ignore_rows(before)
    real_write = A.write_ocr_ignore_rows
    def locked(_rows): raise PermissionError("open in Excel")
    A.write_ocr_ignore_rows = locked
    at_term(t); op.quick.back.click(); pump(20)
    check("the list open in Excel: the find is back and the line says the reading is still on the list",
          AG.state_of(s.results[t]) == "decide" and "still on this PC" in said[-1], said)
    A.write_ocr_ignore_rows = real_write; op.undo_last(); pump(); op.decided = real_decided
    from skqt import cardtiles as CT
    b = next(b for b in op.bar.why.values() if isinstance(b, CT.Tile))
    was, name = b.now, b.name
    b.set_now(True); b.setText("Kestrel")
    check("a choice renamed while it is the label still says so to a screen reader", b.accessibleName() == "Kestrel, its label now", b.accessibleName())
    b.setText(name); b.set_now(was)
    at_term(t); op.set_show_not(False); pump()
    check("its card closes with it", not op.sel and op.bar is None and not bar_on(), op.sel)
    check("Not text: gone again when the tick is off", not [x for x in op.items if x["term"] == t])
else:
    check("Not text can be pressed on a picture", False, op.bar.why["nottext"].toolTip())

CM.expand(op); QB.set_free(None); QM.set_open(False)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
