"""4.359.0 (RL-C, open item 275; his picks 2026-12-27: "Accepted edits go into one Word copy", "Keep it as To Do until marked
done"): every reviewer's comments on a draft in one list, with a decision on each. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import dispositions as DP, effortrec as RR, redlinedoc as RD, reviewlist as RL
from _redlinekit import dele, docx, ins, p, r

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
f = lambda n: os.path.join(tmp, n)   # noqa: E731
S = ["Our approach uses a proven bus and a small team. ", "We believe this is the lowest-risk path.", " It has flown on three missions."]
T1 = ["".join(S), "Two operators cover each shift, and a flight director is on call at all times.", "Our world-class engineers deliver on time. The report is on one page.",
      "A replacement unit can be installed within two days."]
note = lambda i, who, text, d="21": f'<w:comment w:id="{i}" w:author="{who}" w:date="2026-12-{d}T09:00:00Z"><w:p>{r(text)}</w:p></w:comment>'   # noqa: E731
ON = lambda i, inner: f'<w:commentRangeStart w:id="{i}"/>{inner}<w:commentRangeEnd w:id="{i}"/><w:r><w:commentReference w:id="{i}"/></w:r>'   # noqa: E731
B, O, T = "Ben Carter", "Rita Okafor", "Tom Alvarez"
D1 = docx(f("Volume I.docx"), "".join(p(t) for t in T1))
BEN = docx(f("Volume I BC.docx"), "".join([p(r(S[0]), ON(1, dele(S[1], B, 11)), r(S[2])), p("Two operators cover each shift, and a flight director is on call ", dele("at all times", B, 12), ins(r("24 hours a day"), B, 13), "."),
    p("Our ", dele("world-class ", B, 14), "engineers deliver on time. The report is on one page."), p(T1[3])]), note(1, B, "Unsupported. Take it out."))
RITA = docx(f("Volume I RO.docx"), "".join([p(r(S[0]), ON(1, r(S[1])), r(S[2])), p(T1[1]), p(r("Our world-class engineers deliver on time. The report is on "), ON(2, r("one page")), r(".")),
    p(r("A replacement unit can be installed within "), ON(3, dele("two days", O, 15) + ins(r("48 hours"), O, 16)), r("."))]),
    note(1, O, "Keep this. It is our win theme.") + note(2, O, "Show an example page?") + note(3, O, "Match Volume II."))
TOM = docx(f("Volume I TA.docx"), "".join([p(r(S[0] + S[1] + " "), ON(1, r(S[2].strip()))), p(T1[1]), p("Our ", dele("world-class", T, 12), ins(r("experienced"), T, 13), " engineers deliver on time. The report is on one page."),
    p("A replacement unit can be installed within two days, and spares are on site.")]), note(1, T, "Too long."))
rec = RR.Record(tmp)
V1, V2 = {"id": "v1", "label": "Draft 1", "path": D1}, {"id": "v2", "label": "Draft 2", "path": ""}
L = RL.Reviews(rec, "doc1", "Volume I", [V1])
check("a draft with no comments has an empty list", L.rows() == [] and L.counts() == {"all": 0, "open": 0, "todo": 0, "lost": 0, "same": 0} and L.people() == [])
a = L.add_copy(BEN)
check("a reviewed copy's comments join the list", (a["added"], a["same"], a["who"], a["found"]) == (3, False, [B], 3), a)
b = L.add_copy(RITA)
check("... the second reviewer's too", (b["added"], b["who"]) == (3, [O]), b)
rows = L.rows()
check("one list in page order", [(x["author"], x["kind"]) for x in rows] == [(B, "Strike"), (O, "Comment"), (B, "Replace"), (B, "Strike"), (O, "Comment"), (O, "Replace")],
      [(x["author"], x["kind"]) for x in rows])
check("... in the reviewer comment record the app already has, no second one", len(rec.data[DP.KEY]) == 6 and all(x["source"] == "markup" and x["text"] for x in rec.data[DP.KEY]))
check("... each with who, the copy and its date", rows[0]["copy"]["file"] == "Volume I BC.docx" and rows[0]["date"].startswith("2026-12-01") and rows[0]["copy"]["kind"] == "Word file", rows[0].get("copy"))
G = L.groups()
check("comments on the same words are together", [len(g) for g in G] == [2, 1, 1, 1, 1] and {x["author"] for x in G[0]} == {B, O}, [len(g) for g in G])
check("the same copy again adds nothing", L.add_copy(BEN)["same"] is True and len(L.rows()) == 6)
again = f("renamed.docx"); open(again, "wb").write(open(BEN, "rb").read())
check("... under another name too", L.add_copy(again)["same"] is True and len(L.rows()) == 6)
c = L.counts()
check("the counts", c == {"all": 6, "open": 6, "todo": 0, "lost": 0, "same": 1}, c)

ben, rita = rows[0]["id"], rows[1]["id"]
L.decide(ben, "Accept")
x = L.get(rita)
check("accepting an edit rejects the undecided comment that clashes with it, and says whose was accepted", L.get(ben)["disposition"] == "Accept"
      and x["disposition"] == "Reject" and x["reason"] == "Ben Carter's edit accepted instead", (x["disposition"], x["reason"]))
L.undo()
check("Undo puts both back", not L.get(ben)["disposition"] and not L.get(rita)["disposition"] and not L.get(rita)["reason"])
L.decide(rita, "Accept")
check("accepting a note rejects nothing, and the note is To Do", not L.get(ben)["disposition"] and L.state(L.get(rita)) == "To Do" and L.counts()["todo"] == 1)
L.decide(ben, "Accept")
check("an accepted note stays accepted when an edit on its words is accepted", L.state(L.get(rita)) == "To Do" and L.state(L.get(ben)) == "Accepted")
L.decide(rita, "Done", owner="Dana Whitlock")
check("Mark Done, with who does it", L.state(L.get(rita)) == "Done" and L.get(rita)["owner"] == "Dana Whitlock" and L.counts()["todo"] == 0)
L.decide(ben, "")
check("Change opens one again", L.state(L.get(ben)) == "To Decide")
err = L.decide(rows[2]["id"], "Reject")
check("a reason for a Reject is not asked for", err == "" and L.state(L.get(rows[2]["id"])) == "Rejected", err)
L.decide(rows[2]["id"], "Reject", reason="The hours are fixed")
check("... and can be given", L.get(rows[2]["id"])["reason"] == "The hours are fixed")
check("the older page still asks for one on its own comments", DP.set_disposition(rec, DP.add(rec, "Red", "Too long"), "Reject") == "Say why it is rejected.")
check("... and they are not on this list", len(L.rows()) == 6)

# ---- a late copy, made on the draft as it was; the words after "two days" were typed with Track Changes off
c = L.add_copy(TOM)
check("a late copy joins the same list", (c["added"], c["found"], len(L.rows())) == (2, 2, 8), c)
check("... words typed with Track Changes off are counted, not taken for ours", c["edits"] == 1, c)
two = next(g for g in L.groups() if any(x["author"] == T and x["kind"] == "Replace" for x in g))
check("... beside the earlier comment on the same words", {x["author"] for x in two} == {B, T}, [x["author"] for x in two])
tom = next(x["id"] for x in two if x["author"] == T); ben2 = next(x["id"] for x in two if x["author"] == B)
L.decide(ben2, "Accept"); L.decide(tom, "Accept")
check("choosing the other edit swaps the two", L.state(L.get(tom)) == "Accepted" and L.get(ben2)["reason"] == "Tom Alvarez's edit accepted instead", L.get(ben2)["reason"])
L.decide(tom, "Reject")
check("... and the one it had put aside is open again", L.state(L.get(ben2)) == "To Decide" and not L.get(ben2)["reason"], L.state(L.get(ben2)))
L.decide(tom, "Accept")

# ---- a second copy by one reviewer: both stay, the comment in both is one
BEN2 = docx(f("Volume I BC2.docx"), "".join([p(r(S[0]), ON(1, dele(S[1], B, 11)), r(S[2])), p(r("Two "), ON(2, r("operators")), r(T1[1][13:])), p(T1[2]), p(T1[3])]), note(1, B, "Unsupported. Take it out.") + note(2, B, "Or three?", "22"))
n = L.add_copy(BEN2)
check("a second copy from one reviewer: its new comment joins, the one in both stays one", n["added"] == 1 and n["had"] == 1 and len(L.rows()) == 9, n)
L.undo()
check("Undo takes a copy just added out again", len(L.rows()) == 8 and len(L.copies()) == 3, len(L.rows()))

# ---- the next draft
rec.save()
T2 = [T1[0].replace(" It has flown on three missions.", " It has flown."), *T1[1:]]
D2 = docx(f("Volume I v2.docx"), "".join(p(t) for t in ["A new first paragraph.", *T2])); V2["path"] = D2
L2 = RL.Reviews(RR.Record(tmp), "doc1", "Volume I", [V1, V2])
st = {(x["author"], x["kind"], x["words"][:9]): L2.state(x) for x in L2.rows()}
check("the next draft holds what is not decided and what is To Do, no more", set(st.values()) <= {"To Decide", "To Do"} and len(st) == len([x for x in L.rows() if L.state(x) in ("To Decide", "To Do")]), st)
check("... marked with the draft they came from", all(x["from"] == "Draft 1" for x in L2.rows()))
lost = [x for x in L2.rows() if x["at"] is None]
check("one whose words are gone is listed as not found, never dropped", [(x["author"], x["note"]) for x in lost] == [(T, "Too long.")] and L2.counts()["lost"] == 1, [(x["author"], x["words"]) for x in lost])
check("... last in the list", L2.rows()[-1]["at"] is None)
old = RL.Reviews(RR.Record(tmp), "doc1", "Volume I", [V1, V2], at="v1")
check("the draft before still shows its own list, to look at", len(old.rows()) == 8 and old.look_only and not L2.look_only)
i = next(x["id"] for x in L2.rows() if x["at"] is not None)
L2.decide(i, "Accept")
check("a comment decided on the new draft stays on its list", i in [x["id"] for x in L2.rows()])

for name, path, says in (("a copy of another document", docx(f("other.docx"), p("Invoices are due on the first ", ins(r("business "), B, 1), "day of each month.") + p("Late invoices are held for the next month.")), "does not look like"),
                         ("a copy with nothing marked", docx(f("clean.docx"), "".join(p(t) for t in T1)), "no comments")):
    try:
        L.add_copy(path); check(f"{name} is refused", False)
    except ValueError as e:
        check(f"{name} is refused, in words", says in str(e), e)
other = RR.Record(tmp); other.data["notes"] = [{"text": "kept by another page"}]; other.save()
L2.decide(next(x["id"] for x in L2.rows()), "")
check("what another page saved meanwhile is not lost", RR.Record(tmp).data["notes"] == [{"text": "kept by another page"}])
check("each draft in the list is only read", RD.Doc(D1).paras and [q.text() for q in RD.Doc(D1).paras] == T1)
# ---------------------------------------------------------------- a save that is refused
L3 = RL.Reviews(RR.Record(tmp), "doc1", "Volume I", [V1])
pair = next((x, y) for x in L3.rows() for y in L3.clashes(x) if x["kind"] != "Comment")
for x in pair:
    L3.decide(x["id"], "")
had = lambda: {c["id"]: c.get("disposition", "") for c in RR.Record(tmp).data[DP.KEY]}   # noqa: E731
real, was, undos = RR.Record.save, had(), len(L3._undo)


def refusing(after):
    """A record whose save is refused after so many went through."""
    left = [after]

    def save(self):
        if left[0] <= 0:
            raise OSError(28, "full")
        left[0] -= 1
        real(self)
    return save


def refused(do, after=0):
    RR.Record.save = refusing(after)
    try:
        do()
    except OSError:
        return True
    finally:
        RR.Record.save = real
    return False


went = refused(lambda: L3.decide(pair[0]["id"], "Accept"), 1)
now = had()
check("an edit accepted and the one it rejects are saved together or not at all", (now == was) if went else (now[pair[0]["id"]], now[pair[1]["id"]]) == ("Accept", "Reject"), (went, now))
if not went:
    L3.undo()
check("a decision that could not be saved changes nothing", refused(lambda: L3.decide(pair[0]["id"], "Accept")) and had() == was and L3.state(L3.get(pair[0]["id"])) == RL.OPEN)
check("... and leaves nothing to undo", len(L3._undo) == undos, (len(L3._undo), undos))
check("nor does a name that could not be saved", refused(lambda: L3.give(pair[0]["id"], "Dana Whitlock")) and len(L3._undo) == undos and not L3.get(pair[0]["id"]).get("owner"))
L3.decide(pair[0]["id"], "Accept")
check("an Undo that could not be saved can be tried again", refused(L3.undo) and len(L3._undo) == undos + 1 and L3.state(L3.get(pair[0]["id"])) == RL.YES)
check("... and then puts it back", L3.undo() and had() == was and len(L3._undo) == undos)
print("TEST_REVIEWLIST43590", "OK" if all(checks) else "FAILED", f"({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
