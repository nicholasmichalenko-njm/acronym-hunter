"""4.321.0 (QA-2): the customer's answers, without windows: ours are found by wording and number, one the app is unsure of is asked,
every other company's is listed; nothing takes effect until it is reviewed; what each pick does (stays with a requirement, a
fact on the Wall of Truth, nothing); a second file repeats nothing; an answer that changed is reviewed again. Fictional (Kestrel)."""
import datetime, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import custqa as Q, custqaset as S, effortrec as R, qaanswers as QA, sendto as ST, walloftruth as WT

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
root = os.path.join(tmp, "data")
rec = R.Record(root)
row = lambda no, q, a, ref="": {"no": str(no), "question": q, "answer": a, "ref": ref}
a = Q.add(rec, "Will the Government accept a 25-page Volume II?", sid="R1")
b = Q.add(rec, "Is CDRL A003 due monthly or quarterly?", owner="Dana Reyes")
c = Q.add(rec, "Will the Government provide a list of approved ground station sites?")
d = Q.add(rec, "Can the site visit be virtual?")
for i in (a, b, c):
    Q.update(rec, i, status="Submitted")
FILE = [row(1, "How many ground stations does the program operate today?", "Four ground stations are in operation."),
        row(2, "Will the Government accept a 25-page Volume II?", "No. Volume II remains at 20 pages.", "L.4.2"),
        row(3, "Is CDRL A003 due monthly, or quarterly", "Monthly."),
        row(4, "Is there a list of ground station sites the Government will approve?", "See Attachment 7."),
        row(5, "Will the Government accept a 35-page Volume II?", "No."),
        row(6, "When is award expected?", "")]
got = QA.take(rec, FILE, "Q&A Set 1.xlsx", version="v1")
rec = R.Record(root)
check("counts: ours, asked, others, no answer", (got["ours"], got["ask"], got["others"], got["blank"]) == (2, 2, 1, 1), got)
q = Q.get(rec, a)
check("ours, found by its wording: answered, with the file", q["status"] == "Answered" and q["answer"].startswith("No. Volume II") and q["answer_doc"] == "Q&A Set 1.xlsx")
check("... a comma and a question mark do not matter", Q.get(rec, b)["answer"] == "Monthly.")
xs = {x["question"]: x for x in QA.items(rec)}
check("not quite our words: asked, never guessed", xs[FILE[3]["question"]]["ask"] == [c] and Q.get(rec, c)["status"] == "Submitted", xs[FILE[3]["question"]])
check("one number different is not the same question", xs[FILE[4]["question"]]["ask"] == [a], xs[FILE[4]["question"]])
check("another company's is listed", not xs[FILE[0]["question"]]["mine"] and not xs[FILE[0]["question"]]["ask"])
check("the file is remembered as read", QA.was_read(rec, "v1") and not QA.was_read(rec, "v2"))
check("everything waits for a review", len(QA.to_review(rec)) == 5 and all(not x["pick"] for x in QA.items(rec)))
check("... and nothing took effect", not ST.items(rec) and not WT.items(rec))
today = datetime.date(2026, 12, 23)
check("the line says so, and stands out", S.state(rec, None, today)["loud"] and S.state(rec, None, today)["says"].startswith("Answers in, 5 to review"), S.state(rec, None, today))
check("... with the new question too", "1 new question" in S.state(rec, None, today)["says"], S.state(rec, None, today)["says"])

k = "q:" + a
check("one still asked about cannot be reviewed first", not QA.review(rec, xs[FILE[3]["question"]]["key"], "nothing"))
check("explains: it needs its requirement", not QA.review(rec, k, "explains"))
check("explains: stays with the requirement", QA.review(rec, k, "explains", place="R1", label="L.4.2", who="Pat Lee"))
r = ST.received(rec, "requirement", "R1")
check("... words, source and who", len(r) == 1 and r[0]["text"] == "No. Volume II remains at 20 pages." and r[0]["from"]["kind"] == "answer" and r[0]["from"]["id"] == k and r[0]["who"] == "Pat Lee", r)
x = QA.get(rec, k)
check("... and it is reviewed", x["pick"] == "explains" and not x["to_review"] and x["where"] == "L.4.2", x)
k1 = xs[FILE[0]["question"]]["key"]
check("a fact: what it is and its value", not QA.review(rec, k1, "fact", label="Ground stations") and QA.review(rec, k1, "fact", label="Ground stations in operation", value="4"))
t = WT.items(rec)
check("... on the Wall of Truth, with the answer as its source", len(t) == 1 and t[0]["value"] == "4" and "Q&A Set 1.xlsx" in t[0]["source"] and "question 1" in t[0]["source"], t)
check("nothing for us", QA.review(rec, "q:" + b, "nothing") and QA.get(rec, "q:" + b)["pick"] == "nothing")
check("a pick there is no such thing as is refused", not QA.review(rec, "q:" + b, "maybe"))

# ---- the ones asked
k3 = xs[FILE[3]["question"]]["key"]
check("this is ours: the answer moves to our question", QA.settle(rec, k3, c) == "q:" + c and Q.get(rec, c)["answer"] == "See Attachment 7." and QA.get(rec, k3) is None)
k4 = xs[FILE[4]["question"]]["key"]
check("not ours: it is another company's", QA.settle(rec, k4, "") == k4 and QA.get(rec, k4)["ask"] == [] and not QA.get(rec, k4)["mine"])
check("two left to review", len(QA.to_review(rec)) == 2)

# ---- a second file that repeats the first
got = QA.take(rec, FILE[:5] + [row(7, "Is overtime allowed?", "Yes.")], "Q&A Set 2.xlsx", version="v2")
check("a second file repeats nothing", (got["same"], got["others"], got["ours"], got["ask"]) == (5, 1, 0, 0), got)
got = QA.take(rec, [row(2, "Will the Government accept a 25-page Volume II?", "Yes, 25 pages.")], "Q&A Set 3.xlsx", version="v3")
x = QA.get(rec, k)
check("an answer that changed is reviewed again, the old one kept", got["ours"] == 1 and x["to_review"] and x["was"][-1]["answer"].startswith("No."), x)
check("... until then the old words stay where they were sent", ST.received(rec, "requirement", "R1")[0]["text"].startswith("No."))
QA.review(rec, k, "explains", place="R2", label="L.4.3")
check("... then the new ones take their place", not ST.received(rec, "requirement", "R1") and ST.received(rec, "requirement", "R2")[0]["text"] == "Yes, 25 pages.")
QA.review(rec, k1, "nothing")
check("a fact picked otherwise later leaves the wall", not WT.items(rec))
QA.review(rec, k1, "fact", label="Ground stations", value="4"); WT.update(rec, WT.items(rec)[0]["id"], value="5"); QA.again(rec, k1)
check("... but not one changed since", WT.items(rec)[0]["value"] == "5" and QA.get(rec, k1)["to_review"])

# ---- typed by hand, and an effort from before
Q.update(rec, d, answer="Yes, on request.")
check("an answer typed by hand is reviewed too", QA.get(rec, "q:" + d)["to_review"])
rec2 = R.Record(os.path.join(tmp, "old")); o = Q.add(rec2, "Old?", sid="R9"); Q.get(rec2, o).update(status="Answered", answer="Old answer."); rec2.save()
check("one answered before 4.321.0 asks for nothing", not QA.to_review(rec2) and S.state(rec2, None, today)["says"] == "Answered")
rec3 = R.Record(os.path.join(tmp, "none")); QA.take(rec3, FILE[:1], "Q&A.xlsx")
check("we asked nothing: the others' answers still show", S.state(rec3, None, today)["show"] and S.state(rec3, None, today)["says"] == "Answers in, 1 to review", S.state(rec3, None, today))
check("a file not read yet shows on the line", S.state(R.Record(os.path.join(tmp, "n2")), None, today, files=1) ["says"] == "Answers are in, not read yet")

# ---- a matrix brought back from Excel is matched by the requirement's own words
import matrixversions as MV
rec4 = R.Record(os.path.join(tmp, "mv")); QA.take(rec4, [row(4, "How is the plan graded?", "It is graded pass or fail.\nSee M.2 for the scale and the reasons used.")], "Q&A.xlsx")
QA.review(rec4, QA.items(rec4)[0]["key"], "explains", place="R1", label="L.1")
said = QA.notes(rec4)["R1"][0]
check("an answer is one line in a cell", "\n" not in said, said)
check("... and its words are left out when rows are matched", QA.own_words("Submit a plan.\n" + said) == "Submit a plan." and QA.own_words("Submit a plan.\nNew direction, not in an amendment yet (Q&A.xlsx, question 4): No plan.") == "Submit a plan.")
check("a row exported with an answer matches the same row without it", MV.match([{"text": "Submit a plan.\n" + said, "ref": "L.1"}], [{"text": "Submit a plan.", "ref": "L.1"}], "sentences") == {0: 0})

# ---- sendto itself
n = rec.data.get("notes", []); i = ST.send(rec, "note", "n1", "the note", "words", "section", "1.1 Approach", who="A")
check("a place moves with its section", ST.relabel(rec, {"1.1 Approach": "1.2 Approach"}) == 1 and ST.received(rec, "section", "1.2 Approach")[0]["id"] == i)
check("where a thing went", [x["id"] for x in ST.went(rec, "note", "n1")] == [i])
check("a kind this version does not know is kept", ST.items(R.Record(root))[-1]["from"]["kind"] == "note" and ST.send(rec, "x", "1", "", "w", "moon", "m"))
check("take back", ST.take_back(rec, i) and not ST.went(rec, "note", "n1") and not ST.take_back(rec, i))
print(f"TEST QAANSWERS 43210 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
