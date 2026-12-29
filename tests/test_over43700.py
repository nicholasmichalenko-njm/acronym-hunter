"""4.370.0 (open item 302, MO-1): a matrix laid over the solicitation: which rows cover each requirement, by the share of
the requirement's own words a row carries; what is different says Look At, never Found; the answers a person gives."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matrixover as MO
import over_fixture as F
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def lay(texts, rows, answers=None, **more):
    ps = MO.passages(F.items([(F.L, "L.1", t) if isinstance(t, str) else t for t in texts]))
    for p in ps:
        p.update(more)
    return MO.Over(ps, [{"n": n, "text": t} if isinstance(t, str) else dict(t, n=n) for n, t in enumerate(rows, 2)], answers)


def one(text, *rows, **more):
    o = lay([text], rows, **more)
    k = o.links(o.passages[0]["id"])
    return o.state(o.passages[0]["id"]), (k[0]["why"] if k else ""), o


# ---- the counts, on the set the cut-off was chosen on and on the one it was not
for name, made, floor in (("worked", F.WORKED, 22), ("held", F.HELD, 21)):
    c = F.count(MO.Over(MO.passages(F.items()), F.rows(made)), made)
    print("  ", name, {k: v if isinstance(v, int) else len(v) for k, v in c.items()})
    check(f"{name}: no requirement says Found that is not", not c["wrong"], c["wrong"])
    check(f"{name}: none is missed", not c["missed"], c["missed"])
    check(f"{name}: {floor} or more of {c['want']} say what a person would", c["right"] >= floor, (c["right"], c["looks"]))
    check(f"{name}: at most two ask that needn't", len(c["looks"]) <= 2, c["looks"])

# ---- what is different is asked, in words
s, why, o = one("The offeror shall identify no more than three contracts performed within the last five years.",
                "The offeror shall identify no more than five contracts performed within the last three years.")
check("the same numbers beside other words are different", s == "look" and "numbers" in why, (s, why))
k = o.links(o.passages[0]["id"])[0]
check("... and they are marked on both sides", [[t[a:b] for a, b in m] for t, m in ((o.passages[0]["full"], k["marks"]), (k["row"]["text"], k["row_marks"]))]
      == [["three", "five"], ["five", "three"]], k)
s, why, _o = one("The presentation shall not exceed 60 minutes.", "The presentation shall not exceed 45 minutes.")
check("a changed number", s == "look" and "number" in why, (s, why))
s, why, _o = one("The cargo vehicle shall deliver 3,000 kg per mission.", "The cargo vehicle shall deliver 3000 kg per mission.")
check("3,000 and 3000 are the same number", s == "ok", (s, why))
s, why, _o = one("The offeror shall provide its top ten risks.", "The offeror shall provide its top 10 risks.")
check("ten and 10 are the same number", s == "ok", (s, why))
s, why, _o = one("The Contractor shall submit two (2) copies of each report.", "The Contractor shall submit two copies of each report.")
check("two (2) is two", s == "ok", (s, why))
s, why, _o = one("A basis of estimate shall be provided for every labor category.", "A basis of estimate should be provided for every labor category.")
check("shall became should", s == "look" and "should" in why, (s, why))
s, why, _o = one("The Contractor shall not connect the system to the internet.", "The Contractor shall connect the system to the internet.")
check("a not that is gone", s == "look" and "not" in why, (s, why))
s, why, _o = one("Proposals shall be submitted through the portal; proposals sent by e-mail will not be accepted.",
                 "Submit proposals through the portal. E-mailed proposals will not be accepted.")
check("a not in the row's second sentence is there", s == "ok", (s, why))
s, why, _o = one("The Program Manager and Chief Engineer must present.", "Propose a Program Manager, Chief Engineer, and Safety Lead as key personnel.")
check("a short requirement with its verb missing is never Found", s != "ok", (s, why))
s, why, _o = one("The crane shall lift no less than 65 tons.", "The crane shall lift no more than 65 tons.")
check("no less became no more", s == "look", (s, why))
s, why, _o = one("Describe the design, including berths, cranes, utilities and stormwater controls.", "Describe the design, including berths, cranes and utilities.")
check("a part left out", s == "look" and "isn't in the row" in why, (s, why))
s, why, o = one("Each volume shall include a list of acronyms.", "Each volume shall include a list of acronyms.")
check("the same words are Found, with nothing to say", s == "ok" and not why, (s, why))

# ---- both ways
o = lay(["No single file shall exceed 25 MB.", "Files shall not contain macros."], ["Files shall not contain macros, and no single file shall exceed 25 MB."])
check("one row covers two requirements", [o.state(p["id"]) for p in o.passages] == ["ok", "ok"], [o.links(p["id"]) for p in o.passages])
check("... and its places are both", [p["text"][:5] for p in o.places(2)] == ["No si", "Files"], o.places(2))
o = lay(["The Contractor shall sample discharged water weekly and report the results to the Contracting Officer within 5 days."],
        ["Sample discharged water weekly.", "Report the sample results to the Contracting Officer within 5 days."])
check("two rows cover one requirement between them", o.state(o.passages[0]["id"]) == "ok" and len(o.links(o.passages[0]["id"])) == 2,
      (o.state(o.passages[0]["id"]), o.links(o.passages[0]["id"])))
o = lay([(F.L, "L.1", "Each volume shall include a list of acronyms."), (F.W, "4.1", "Each volume shall include a list of acronyms.")],
        ["Each volume shall include a list of acronyms."])
check("the same words in two sections: the row covers both", [o.state(p["id"]) for p in o.passages] == ["ok", "ok"])
o = lay(["Volume I, Technical, shall not exceed 40 pages.", "Volume II, Management, shall not exceed 25 pages."], ["Volume I, Technical, shall not exceed 40 pages."])
check("a row that is another requirement word for word is not a near one for this", [o.state(p["id"]) for p in o.passages] == ["ok", "no"],
      [(o.state(p["id"]), o.links(p["id"])) for p in o.passages])
o = lay(["The Contractor shall treat runoff."], ["The Contractor shall provide a safe place to work."])
check("words every requirement has are no match", o.state(o.passages[0]["id"]) == "no" and o.loose() == [2], (o.links(o.passages[0]["id"]), o.loose()))

# ---- what is marked
ps = MO.passages(F.items([(F.L, "L.1", "The Government is interested in a safe port."), (F.L, "L.1", "Offerors should round all prices."),
                          (F.L, "L.1", "Offerors shall round all prices."), (F.M, "M.1", "The Government will evaluate the design."),
                          (F.L, "L.1", "Describe the design."), (F.W, "3.1", "The Government will provide a crane.")]))
check("shall, orders and evaluation are requirements; should is marked apart; the rest is background",
      [p["kind"] for p in ps] == ["", "soft", "must", "eval", "must", ""], [(p["kind"], p["text"]) for p in ps])
o = MO.Over(ps, [])
check("should lines are left out of the counts", o.counts() == {"ok": 0, "look": 0, "no": 3, "all": 3}, o.counts())
check("... background has no state", o.state(ps[0]["id"]) == "", o.state(ps[0]["id"]))
check("a section's count", o.section(ps[2]["file"], "L.1") == (0, 2), o.section(ps[2]["file"], "L.1"))
check("the next to look at goes on, and starts again at the end", [o.next(None)["id"], o.next(ps[2]["id"])["id"], o.next(ps[4]["id"])["id"]] == [ps[2]["id"], ps[3]["id"], ps[2]["id"]])

# ---- a page read from a picture
s, why, _o = one("The offeror shall provide a transition p1an for the harbor.", "The offeror shall provide a transition plan for the harbor.", picture=True)
check("read from a picture, close: Look At, saying so", s == "look" and "picture" in why, (s, why))
s, why, _o = one("The offeror shall provide a transition plan.", "The offeror shall provide a transition plan.", picture=True)
check("... the same words are Found", s == "ok", (s, why))

# ---- the answers
class A:
    def __init__(self): self.d = {}
    def get(self, p, r): return self.d.get((MO.key(p), MO.key(r)), "")
    def adds(self, p): return False
a = A()
T, R1 = "A basis of estimate shall be provided for every labor category.", "A basis of estimate should be provided for every labor category."
a.d[(MO.key(T), MO.key(R1))] = "yes"
o = lay([T], [R1], a)
check("answered It's Covered: Found, and says who said so", o.state(o.passages[0]["id"]) == "ok" and o.links(o.passages[0]["id"])[0]["said"] == "yes", o.links(o.passages[0]["id"]))
a.d[(MO.key(T), MO.key(R1))] = "no"
o = lay([T], [R1], a)
check("answered Not Covered: Not Found", o.state(o.passages[0]["id"]) == "no" and not o.links(o.passages[0]["id"]))
o = lay([T], [R1.replace("labor", "material")], a)
check("the row's words changed: asked again", o.state(o.passages[0]["id"]) == "look", o.links(o.passages[0]["id"]))
a.d = {(MO.key("The Project Manager must present."), MO.key("The PM will be there.")): "yes"}
o = lay(["The Project Manager must present."], ["The PM will be there."], a)
check("a row picked by hand covers it", o.state(o.passages[0]["id"]) == "ok" and o.places(2), o.links(o.passages[0]["id"]))

# ---- fast enough to redraw while a person works
import time
big = [(F.W, f"{n // 20}.{n % 20}", f"The Contractor shall maintain item {n} of type {n * 7 % 997} in bay {n % 31} using method {n * 13 % 499}.") for n in range(4000)]
t = time.process_time()
o = MO.Over(MO.passages(F.items(big)), [{"n": n + 2, "text": x[2]} for n, x in enumerate(big[:1500])])
t = time.process_time() - t
check("4,000 requirements against 1,500 rows in under 15 seconds of work", t < 15, round(t, 1))
check("... each row on its own requirement", o.counts()["ok"] == 1500, o.counts())

print(f"OVER {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
