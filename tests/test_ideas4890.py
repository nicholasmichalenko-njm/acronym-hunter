"""4.89.0 (S6): the idea tray's rules (ideas): cards of our own, from a piece (its customer reference kept), typed, from
the evaluation factors and from the marked customer headings; a heading made from one card or a group; a writing note
on a heading; Park; Back to the tray; key points as Theme cards (the capture itself); pieces sent with Send to Outline
as To mark cards until marked; what the setup and the packet say; and the cards and the outline's links kept when the
matrix is saved and opened again, through a renumbering. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import compliance as C, custstruct as CS, effortrec as RR, excerpts as EX, ideas as I, outline_ops as O, setupdoc as SD
import structmark as SMK

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def item(i, text, **kw):
    it = {"id": i, "text": text, "decision": "", "suggest": "", "file": "Kestrel_Section_L.pdf", "section": "L", "type": "Requirement",
          "map": "", "lead": "", "context_for": "", "where": "", "page": 3}
    it.update(kw)
    return it


d = tempfile.mkdtemp()
M = C.Matrix(os.path.join(d, "Kestrel_Matrix.xlsx"), "Kestrel")
M.items = [item("K-1", "L.3.2 Technical Approach"), item("K-2", "The Offeror shall describe its approach to thermal control in the vacuum chamber."),
           item("K-3", "Volume II shall be organized as follows"), item("K-4", "The Offeror shall describe staffing.")]
it = {x["id"]: x for x in M.items}
M.outline[:] = []
O.add(M, "Technical Approach"); O.add(M, "Management")
rec = RR.Record(os.path.join(d, "rec"))
CS.mark(M, it["K-1"], "L.3.2", "Technical Approach", 2)

c = I.from_piece(M, it["K-2"])
check("a card from a piece: its first words, tagged Requirement, the customer's reference and page kept", c["title"].startswith("The Offeror shall")
      and c["title"].endswith("...") and c["tag"] == "Requirement" and c["ref"] == "L.3.2" and c["page"] == "3", c)
check("... found again by its piece", I.for_piece(M, "K-2") is c and I.for_piece(M, "K-4") is None)
t = I.add(M, "Digital twin discriminator", "Proof: the pilot", "Theme")
check("a typed card", t["id"] != c["id"] and I.own(M, t["id"])["note"] == "Proof: the pilot")
check("a tag outside the list is Theme", I.add(M, "x", tag="Nonsense")["tag"] == "Theme")
I.remove(M, I.store(M)[-1]["id"])
xk = EX.add(rec, "keypoint", [EX.part_of(it["K-4"])], note="staffing is a hot spot")
CS.send(M, it["K-3"])
cs = I.cards(M, rec)
check("the cards: ours, the key point as Theme, the sent piece as To mark", [x["kind"] for x in cs] == ["own", "own", "kp", "tm"]
      and cs[2]["tag"] == "Theme" and cs[3]["tag"] == "To mark", [(x["kind"], x["tag"]) for x in cs])
check("... all not yet placed", I.counts(M, rec) == {I.NOT_PLACED: 4, I.PLACED: 0, I.PARKED: 0})

lab = I.make_heading(M, [t["id"]], "1 Technical Approach", "after")
check("a heading from a card, after the target, at its level", [o["title"] for o in M.outline] == ["Technical Approach", "Digital twin discriminator", "Management"]
      and M.outline[1]["idea"] == t["id"] and I.placed_in(M, t["id"]) == [lab], [o["title"] for o in M.outline])
lab2 = I.make_heading(M, [c["id"]], C.outline_label(M.outline[0]), "before", title="Thermal")
check("before the target", [o["title"] for o in M.outline][:2] == ["Thermal", "Technical Approach"])
check("a To mark card never becomes a heading by itself", I.make_heading(M, ["tm:K-3"]) is None)
ta = next(C.outline_label(o) for o in M.outline if o["title"] == "Technical Approach")
I.unplace(M, rec, c["id"])
check("Back to the tray: the heading it made stays and forgets it", any(o["title"] == "Thermal" for o in M.outline)
      and not any(o.get("idea") == c["id"] for o in M.outline) and I.card(M, rec, c["id"])["status"] == I.NOT_PLACED)
check("a writing note on a heading", I.attach(M, rec, c["id"], ta) and M.outline[O.index_of(M, ta)]["ideas"] == [c["id"]]
      and not I.attach(M, rec, c["id"], ta))
check("a key point as a note is put in that section, as a placed capture", I.attach(M, rec, "kp:" + xk, ta) and EX.get(rec, xk)["sections"] == [ta]
      and I.card(M, rec, "kp:" + xk)["status"] == I.PLACED)
check("a To mark card is not a note", not I.attach(M, rec, "tm:K-3", ta))
o_ta = M.outline[O.index_of(M, ta)]
lines = I.setup_lines(M, o_ta, EX.excerpts(rec))
check("the setup: Idea: title. note (source)", lines == [("Idea: " + c["title"] + " (L.3.2, p. 3)", "pm")], lines)
o_dt = next(o for o in M.outline if o["title"] == "Digital twin discriminator")
check("a heading made from a typed card says Inspired by with its title", I.setup_lines(M, o_dt) == [("Inspired by: Digital twin discriminator", "note")],
      I.setup_lines(M, o_dt))
check("the packet's rows", I.packet_rows(M, ta) == [{"text": c["title"], "note": "", "where": "L.3.2, p. 3"}], I.packet_rows(M, ta))
g1, g2 = I.add(M, "Schedule realism"), I.add(M, "Risk register")
gl = I.make_heading(M, [g1["id"], g2["id"]], title="Schedule and risk")
og = M.outline[O.index_of(M, gl)]
check("one heading from a group: the first made it, the rest are its notes", og["idea"] == g1["id"] and og["ideas"] == [g2["id"]]
      and og["level"] == 1 and M.outline[-1] is og)
check("Park: counted apart, and back", I.park(M, "tm:K-3") and I.card(M, rec, "tm:K-3")["status"] == I.PARKED
      and I.park(M, "tm:K-3", False) and I.card(M, rec, "tm:K-3")["status"] == I.NOT_PLACED)
check("order: Not yet placed, Parked, Placed", [x["status"] for x in I.cards(M, rec)] == sorted([x["status"] for x in I.cards(M, rec)], key=I.STATUS_ORDER.get))
SMK.marks(M)[it["K-3"]["id"]] = {"level": "h1"}
check("a sent piece once marked leaves the tray", I.card(M, rec, "tm:K-3") is None)
rec.data["eval_factors"] = [{"id": "f1", "name": "Technical", "order": 1}, {"id": "f2", "name": "Approach", "parent": "f1", "order": 1}]
check("the evaluation factors, each once", I.add_factors(M, rec) == 2 and I.add_factors(M, rec) == 0
      and [x["ref"] for x in I.store(M) if x.get("fac")] == ["Evaluation factor", "Subfactor"])
check("the marked customer headings, each once", I.add_heads(M) == 1 and I.add_heads(M) == 0
      and I.for_piece(M, "K-1")["title"] == "Technical Approach")
check("Remove: one of ours only, and out of the outline", I.remove(M, g2["id"]) and "ideas" not in og and not I.remove(M, "kp:" + xk))
# saved and opened again, through a renumbering
O.move(M, gl, -1)
M.pending = True; M.save()
M2 = C.Matrix(M.path, "Kestrel").load()
o2 = next(o for o in M2.outline if o["title"] == "Schedule and risk")
check("after a save and a reopen: the heading keeps its card, the notes stay with their heading", o2.get("idea") == g1["id"]
      and next(o for o in M2.outline if o["title"] == "Technical Approach").get("ideas") == [c["id"]], [(o["title"], o.get("idea"), o.get("ideas")) for o in M2.outline])
check("... and the cards are kept", [x["id"] for x in SD.setup_of(M2).get("ideas", [])] == [x["id"] for x in I.store(M)])
print(f"IDEAS 4890 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
