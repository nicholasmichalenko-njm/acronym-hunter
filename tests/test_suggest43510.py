"""4.351.0 (SM-A, open item 273): Suggest Meanings, the rules. His words 2026-12-24 15:40 MT: "And this has to consoder the
possibiltes from the acronyms databases and the customer acronym lists. And it should look at the text too". Fictional content."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import acrpropose as SM

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


SOW, ICD = "Kestrel_SOW.docx (section '1. SCOPE', para 1-9)", "Kestrel_ICD.docx (section '2. BOX', para 3-4)"
TEXTS = [(SOW, "The Preliminary Design Review (PDR) is held first. Each payload data recorder stores frames. A Kestrel Relay Mode is planned.\n"
               "The Flight Test Plan covers it, and FTP is short."),
         (ICD, "The Ground Support Equipment is moved. We use the kestrel quality vault here. The interface board turns on. "
               "The Data Need Index shows Departments Need Improvement."),
         ("Kestrel_ICD.docx (section '3. MORE', para 5-5)", "KSO\tKestrel Safety Office\nPart 4 of the plan.")]


def d(**k):
    return dict({"locations": [SOW]}, **k)


def db(*m, **k):
    return d(in_db=True, definitions=list(m), **k)


def run(finds, texts=TEXTS, **k):
    return {r["term"]: r for r in SM.rows(finds, SM.sweep(finds, texts), **k)}


def kinds(r, i=0):
    return [x["kind"] for x in r["meanings"][i]["sources"]]


r = run({"PDR": db("Preliminary Design Review", text_defs=[{"definition": "Preliminary Design Review", "where": SOW}])})["PDR"]
check("the database and the text agree: strong, and the row names both", r["group"] == "strong" and kinds(r) == ["database", "beside"], r)
src = r["meanings"][0]["sources"][1]
check("... with its place and its sentence, the matching words marked", src["where"] == SOW and src["words"].startswith("The Preliminary Design Review (PDR) is held first.")
      and [src["words"][a:b] for a, b in src["marks"]] == ["Preliminary Design Review"] and "payload" not in src["words"], src)
check("... and the first letters of another phrase do not argue with a meaning written beside the term", len(r["meanings"]) == 1, r["meanings"])

r = run({"KAX": db("Kestrel Air Exchange")})["KAX"]
check("only a list has it: strong, and the row says the text never spells it out", r["group"] == "strong" and "never spells it out" in r["note"], r)
r = run({"KSO": d(text_defs=[{"definition": "Kestrel Safety Office", "where": TEXTS[2][0]}])})["KSO"]
check("only the text has it, beside the term: strong, and new to the lists", r["group"] == "strong" and "New to your lists" in r["note"]
      and r["meanings"][0]["sources"][0]["words"] == "KSO Kestrel Safety Office", r)

r = run({"KQV": db("Kestrel Quick Vehicle", "Kestrel Quality Vault", "Kestrel Quiet Valve")})["KQV"]
check("several database meanings, one written in the text: it goes first, the others under it, to check", r["group"] == "check"
      and [m["definition"] for m in r["meanings"]] == ["Kestrel Quality Vault", "Kestrel Quick Vehicle", "Kestrel Quiet Valve"]
      and kinds(r) == ["database", "written"] and "kestrel quality vault" in r["meanings"][0]["sources"][1]["words"], r)
check("... and the row says so", r["note"] == SM.ONE, r["note"])
r = run({"KQV": db("Kestrel Quick Vehicle", "Kestrel Quiet Valve", client_definitions=["Kestrel Query View"], client_sources=["Kestrel Glossary"])})["KQV"]
check("nothing settles it: the customer's list before the database, by its name", [m["definition"] for m in r["meanings"]][0] == "Kestrel Query View"
      and "Kestrel Glossary" in r["meanings"][0]["sources"][0]["name"] and r["group"] == "check", r)
check("... and the row says the text does not say which", r["note"] == SM.SEVERAL, r["note"])
r = run({"PDR": db("Pressure Drop Ratio", text_defs=[{"definition": "Preliminary Design Review", "where": SOW}])})["PDR"]
check("a list and the text disagree: both shown, each with its source, to check", r["group"] == "check" and len(r["meanings"]) == 2
      and {k for i in (0, 1) for k in kinds(r, i)} == {"database", "beside"}, r)

r = run({"GSE": d()})["GSE"]
check("matching first letters only: to check, never strong", r["group"] == "check" and r["meanings"][0]["definition"] == "Ground Support Equipment"
      and kinds(r) == ["letters"], r)
r = run({"KRM": db("Kestrel Relay Mode")})["KRM"]
check("a list's meaning written away from the term is agreement", r["group"] == "strong" and kinds(r) == ["database", "written"], r)
r = run({"IB": d()})["IB"]
check("two letters get no first-letter match", r["group"] == "none" and not r["meanings"], r)
r = run({"IB": db("Interface Board", "Iron Bird")})["IB"]
check("... but the other sources still work, a list's meaning found in the text too", r["meanings"][0]["definition"] == "Interface Board" and "written" in kinds(r), r)
r = run({"ZZQ": d()})["ZZQ"]
check("no source has it: left blank, nothing made up", r["group"] == "none" and r["meanings"] == [], r)

pic = "Kestrel_ICD.docx (Body, picture 2)"
r = run({"KGX": d(text_defs=[{"definition": "Kestrel Gate Exchange", "where": pic}])})["KGX"]
check("words read from a picture are never strong", r["group"] == "check" and kinds(r) == ["picture"], r)
r = run({"KGX": db("Kestrel Gate Exchange", text_defs=[{"definition": "Kestrel Gate Exchange", "where": pic}])})["KGX"]
check("... though a list with one meaning still is", r["group"] == "strong", r)
r = run({"PDR": db("Preliminary Design Reviews", text_defs=[{"definition": "preliminary design review", "where": SOW}])})["PDR"]
check("the same meaning written two ways is one meaning, in the list's words", [m["definition"] for m in r["meanings"]] == ["Preliminary Design Reviews"], r)
r = run({"PDR": db("Preliminary Design Review", "Payload Data Recorder")}, left_out={"PDR": ["Payload Data Recorder"]})["PDR"]
check("a meaning on the exclusion list for the term is not offered", [m["definition"] for m in r["meanings"]] == ["Preliminary Design Review"], r)
r = run({"PDR": db("[Multiple]", "MULTIPLE: a | b")})["PDR"]
check("the scan's own notes are not meanings", r["group"] == "none", r)
r = run({"PDR": d(custdef_all=[{"definition": "Preliminary Design Review", "where": "Kestrel_SOW.docx (table 1)", "sentence": "PDR Preliminary Design Review"}])})["PDR"]
check("a customer's document that spells it out keeps the sentence it was found in", r["group"] == "strong"
      and r["meanings"][0]["sources"][0]["words"] == "PDR Preliminary Design Review", r)
r = run({"PDR": d(program_meanings=[{"definition": "Preliminary Design Review", "why": "Decided in Kestrel ICD"}])})["PDR"]
check("a meaning decided in another document of the program counts as a list", r["group"] == "strong" and r["meanings"][0]["sources"][0]["name"] == "Decided in Kestrel ICD", r)

rs = SM.rows({"ZZQ": d(), "GSE": d(), "KAX": db("Kestrel Air Exchange")}, SM.sweep({"ZZQ": d(), "GSE": d(), "KAX": db("Kestrel Air Exchange")}, TEXTS))
check("the rows come strong first, then to check, then no meaning", [x["group"] for x in rs] == ["strong", "check", "none"], rs)
long = "Word " * 200 + "the Ground Support Equipment here " + "word " * 200
r = run({"GSE": d()}, [(SOW, long)])["GSE"]
s = r["meanings"][0]["sources"][0]
check("a very long sentence is cut around the words", len(s["words"]) < 330 and [s["words"][a:b] for a, b in s["marks"]] == ["Ground Support Equipment"], s)
check("a line that only wraps on a PDF page is read as one sentence", run({"GSE": d()}, [("a.pdf (p. 2)", "Every crew moves the heavy and slow Ground Support\nEquipment daily. Next.")])["GSE"]
      ["meanings"][0]["sources"][0]["words"] == "Every crew moves the heavy and slow Ground Support Equipment daily.")

# ---- reading the documents
import docx, tempfile
tmp = tempfile.mkdtemp()
x = docx.Document(); x.add_heading("1. SCOPE", 1); x.add_paragraph("The Kestrel Safety Office (KSO) signs."); one = os.path.join(tmp, "Kestrel_SOW.docx"); x.save(one)
bad = os.path.join(tmp, "Kestrel_Bad.docx"); open(bad, "w").write("not a document")
seen = []
texts, missed = SM.read([("", one), ("Technical Volume", one), ("", bad), ("", os.path.join(tmp, "gone.pdf"))], say=lambda k, n, name: seen.append((k, n, name)))
where = [w for w, t in texts if "KSO" in t]
check("each document's text is read by its places, a draft's by its volume", where[0].startswith("Kestrel_SOW.docx (section '1. SCOPE'")
      and where[1].startswith("From our drafts: Technical Volume | section '1. SCOPE'"), where)
check("... a file that cannot be read is named, and the rest is still read", missed == ["Kestrel_Bad.docx", "gone.pdf"], missed)
check("... and it says which file it is on", seen[0] == (1, 4, "Kestrel_SOW.docx") and len(seen) == 4, seen)
check("... Stop ends it after the file it is on", SM.read([("", one), ("", one)], stop=lambda: True)[0] == [])
check("a place in plain words, a draft's too", SM.place(where[0]) == "Kestrel_SOW.docx, 1. SCOPE" and SM.place(where[1]) == "Draft of Technical Volume, 1. SCOPE"
      and SM.place("a.pdf (p. 3)") == "a.pdf, p. 3", [SM.place(w) for w in where])

import time
big = {f"K{a}{b}{c}": db(f"Kestrel {a}lpha {b}eta {c}amma", f"Kestrel {a}ero {b}ravo {c}harlie") for a in "ABCDEFGH" for b in "ABCDEFGH" for c in "ABCDEFGH"}
body = [(f"big.docx (section '1', para {i}-{i})", "The Kestrel Alpha Beta Gamma unit supports the ground crew while each data link is tested against the plan. " * 8) for i in range(1500)]
t0 = time.time(); SM.rows(big, SM.sweep(big, body)); took = time.time() - t0
check(f"512 terms over 1,500 passages in reasonable time ({took:.1f} s)", took < 20, took)
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
