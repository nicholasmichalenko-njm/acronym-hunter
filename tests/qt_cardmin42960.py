"""4.296.0 offscreen: the Decision Card minimized out of view, or the Quick Bar, never both (his words 2026-12-22 14:09 MT:
"it overlaps sometime over the decision card. I need to be able to minimize the decision card out of view and maybe the
quick decision menu only appears if the decision card is minimized. And it disappears when the decision card is expanded.
Buttons are also cramped and crowded"). What the Quick Bar cannot do opens the card for that find only; the page keeps its
size; the buttons have room. Fictional (the Kestrel set) and invented terms."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
_setup = open(os.path.join(HERE, "qt_quickbar42920.py"), encoding="utf-8").read().split("from skqt import cardmin as CM")[0]
exec(compile(_setup, os.path.join(HERE, "qt_quickbar42920.py"), "exec"))      # the same window, effort and scan
from skqt import cardmin as CM, cardclear as CC


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def bar_on():
    return getattr(op, "quick", None) is not None and op.quick.isVisible()


def card_on():
    return op.bar is not None and op.bar.isVisible()


MG.set_size(None); MG.set_free(None); QB.set_chosen(None); CM.expand(op)
for key, what in ((text_key, "typed text"), (PKEY, "a picture")):
    CM.expand(op); show(key); finds = [i for i in open_finds() if pick(i) is not None and op.bar is not None and op.bar.kind == "decide"]
    b = pick(finds[0]); pump()
    check(f"{what}: the Decision Card open, no Quick Bar", card_on() and not bar_on())
    check(f"{what}: ... and no Show Decision Card on the Place Line", not op.b_show_card.isVisible())
    v = MG.host(op).viewport()
    beside = v.width()
    b.min_btn.click(); pump()
    check(f"{what}: minimized: the card is out of view and the Quick Bar shows", not card_on() and bar_on())
    check(f"{what}: ... the page has the card's room", v.width() >= beside + MG.CARD_W - 20, (beside, v.width()))
    check(f"{what}: ... Show Decision Card is outside the page, so it covers no find", op.b_show_card.isVisible()
          and not MG.host(op).isAncestorOf(op.b_show_card))
    wide, both = v.width(), []
    for i in finds[:8]:
        pick(i); pump(2)
        both.append((card_on(), bar_on(), v.width() == wide))
    check(f"{what}: it stays minimized from find to find, the page the same size", all(x == (False, True, True) for x in both), both)
    q = op.quick
    q.btns["edit"].click(); pump()
    check(f"{what}: Edit opens the card for this find, and the Quick Bar goes", card_on() and op.bar.fix_w.isVisible() and not bar_on())
    check(f"{what}: ... inside the page's view, the page not resized", v.width() == wide or op.state == "text", (wide, v.width()))
    check(f"{what}: ... and the find is not under it", not op.bar.geometry().intersects(
          QB._rect(op).translated(MG.host(op).viewport().geometry().topLeft())), (op.bar.geometry(), QB._rect(op)))
    op.bar.keys["Escape"](); pump()
    check(f"{what}: ... Back: minimized again, the Quick Bar back", not card_on() and bar_on() and CM.on())
    op.b_show_card.click(); pump()
    check(f"{what}: Show Decision Card: the card is back, the Quick Bar gone, the page beside it", card_on() and not bar_on()
          and not op.b_show_card.isVisible() and v.width() <= beside + 2, (beside, v.width()))

# ---- a meaning to pick
show(text_key); ti = [i for i in open_finds() if pick(i) is not None and op.bar.kind == "decide"]; pick(ti[0]); CM.minimize(op); pump()
t = op.bar.terms[0]
check("the top line says what Add would add", op.quick.line == f"{t}: no meaning yet" and op.quick.says.isVisible(), op.quick.line)
keep = s.results[t].get("definitions")
s.results[t]["definitions"] = ["Kestrel One", "Kestrel Two"]
pick(ti[0]); pump()
check("several meanings known: Add reads Pick meaning, and the line says why", op.quick.btns["add"].text() == QB.PICK
      and "several meanings" in op.quick.line, (op.quick.btns["add"].text(), op.quick.line))
status = s.results[t].get("status")
op.quick.btns["add"].click(); pump()
check("... it opens the card to pick one and adds nothing", card_on() and not bar_on() and s.results[t].get("status") == status)
pick(ti[0]); pump()
SB.key(op, "enter"); pump()
check("... Enter does the same: no meaning is added unseen", card_on() and s.results[t].get("status") == status)
s.results[t]["definitions"] = keep or []
pick(ti[1]); pump()
check("... the next find is minimized again", not card_on() and bar_on())
op.use_as_meaning("Kestrel Test Meaning"); pump()
check("words used as the meaning: the card opens and shows them", card_on() and op.bar.typed.text() == "Kestrel Test Meaning")
CM.minimize(op); pump()
check("... minimized with it typed: the line says the meaning Add will add", op.quick.line.endswith(": Kestrel Test Meaning"), op.quick.line)

# ---- what the Quick Bar has no buttons for
two = [i for i in ti if op.items[i]["term"] != op.items[ti[0]]["term"]][:1] + [ti[0]]
op.select(two); pump()
check("finds of two terms picked: the card opens (the Quick Bar is for one term)", len(two) == 2 and card_on() and not bar_on())
op.bar.min_btn.click(); pump()
check("... and it can be put away too", not card_on() and not bar_on() and op.b_show_card.isVisible())
CM.expand(op); pump()
check("... and brought back", card_on())
CM.minimize(op); op.select([]); pump()
check("nothing picked: neither shows", not card_on() and not bar_on())
many = next((op.items[i]["term"] for i in ti if sum(x["term"] == op.items[i]["term"] for x in op.items) > 1), None)
if many:
    op.show_term(many); pump()
    check("a term clicked in the Term List, every find of it picked: still the Quick Bar", len(op.sel) > 1 and bar_on() and not card_on())

# ---- a decision, and the next find
pick(ti[0]); pump(); t = op.bar.terms[0]
op.quick.btns["not"].click()
t0 = time.time()
while time.time() - t0 < 5 and (op.bar is None or op.bar.terms[0] == t):
    app.processEvents(); time.sleep(0.02)
pump()
check("Not a term from the Quick Bar: the next find, still minimized", op.bar is not None and op.bar.terms[0] != t and bar_on() and not card_on())
op.undo_last(); pump()

# ---- a card he moved, and Pin
CM.expand(op); pick(ti[0]); MG.move_to(op, (40, 20)); pump()
at = op.bar.pos()
CM.minimize(op); pump(); CM.expand(op); pump()
check("a card he moved comes back where it was", op.bar.pos() == at, (at, op.bar.pos()))
CM.minimize(op); QB._press_key(op, op.bar, "edit"); pump()
check("... minimized, Edit opens it there", card_on() and op.bar.pos() == at, (at, op.bar.pos()))
op.bar.pin_btn.click(); pump()
check("Pin to the Right: the card is open for every find again, in its margin", not CM.on() and card_on() and MG.free_at() is None
      and op.bar.geometry().left() > MG.host(op).viewport().geometry().right())

# ---- the buttons have room
b = pick(ti[0]); pump()
for r in (b.here_row, b.never_row, b.change_row):
    g = [x.geometry() for x in r.tiles[:CT.COLS]]
    check(f"{r.head}: three on a line (4.318.0), at least 6 between buttons", len({x.top() for x in g}) == 1
          and all(y.left() - x.right() - 1 >= 6 for x, y in zip(g, g[1:])), g)
CM.minimize(op); pump()
q = op.quick
g = sorted((x.geometry() for x in q.btns.values()), key=lambda x: x.left())
check("the Quick Bar: 34 high, 8 apart, no word cut off", all(x.height() == 34 for x in g)
      and all(y.left() - x.right() - 1 >= 8 for x, y in zip(g, g[1:]) if x.top() == y.top())
      and all(x.width() >= x.sizeHint().width() for x in q.btns.values()), g)
st = A.load_settings(); st["acr_card_size"] = [330, 600]; st.pop("acr_card_roomy", None); A.save_settings(st)
check("a width set for the smaller tiles opens at the new width, his height kept", MG.width() == MG.CARD_W and MG.size_saved()[1] == 600)
MG.set_size((330, 600))
check("... a narrower one he sets now is kept", MG.width() == 330)
MG.set_size(None); CM.expand(op)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
