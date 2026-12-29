"""Compliance C3 and complements (2.10.0): learn Keep/Drop from decisions (hashed, no RFP words stored), re-learning a
matrix replaces its contribution, cross-check, mapping from similar mapped rows, merge, amendment changes with word
differences, Excel export of changes, PDF source page with the sentence highlighted, sources keep paths."""
import json, os, sys, tempfile
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import compliance as C, complearn as CL

RFP = os.path.join(ROOT, "test_samples", "rfp")


def synth(n_keep=30, n_drop=15):
    """A matrix the way a team decides: offeror duties kept, Government statements and background dropped."""
    keep = ["The Offeror shall describe its approach to {x}.", "The Contractor shall deliver the {x} report monthly.",
            "Provide a plan for {x} with milestones.", "The proposal shall include a {x} matrix."]
    drop = ["The Government will provide {x} after award.", "This section explains the history of {x}.",
            "The Government may review {x} at any time."]
    topics = ["thermal control", "risk management", "configuration", "safety", "software assurance", "quality", "logistics",
              "training", "security", "test"]
    items = []
    for i in range(n_keep):
        t = keep[i % len(keep)].format(x=topics[i % len(topics)])
        it = C.classify(t, "", ("L.4", "Approach"), "") or {"text": t, "lead": "", "section": "L.4", "section_title": "",
                                                          "actor": "Offeror", "type": "Instruction", "strength": "Mandatory",
                                                          "suggest": "Keep", "modal": "shall", "xrefs": "", "compound": False}
        it.update(id=f"K{i}", decision="Keep", file="x.docx", loc="x", key=C.text_key(t), map="")
        items.append(it)
    for i in range(n_drop):
        t = drop[i % len(drop)].format(x=topics[i % len(topics)])
        it = C.classify(t, "", ("C.1", "Background"), "") or {"text": t, "lead": "", "section": "C.1", "section_title": "",
                                                            "actor": "Unclear", "type": "Requirement", "strength": "Check",
                                                            "suggest": "Review", "modal": "", "xrefs": "", "compound": False}
        it.update(id=f"D{i}", decision="Drop", file="x.docx", loc="x", key=C.text_key(t), map="")
        items.append(it)
    return items


def run():
    d = tempfile.mkdtemp()
    model = os.path.join(d, "config", "compliance_learned.json")
    L = CL.Learner(model)
    assert L.p_keep({"text": "x"}) is None and not L.ready()
    items = synth()
    assert L.learn(os.path.join(d, "Kestrel_Compliance_Matrix.xlsx"), items) == 45
    L.save()
    raw = open(model, encoding="utf-8").read()
    for word in ("thermal", "Offeror", "Government", "risk", "Kestrel"):
        assert word.lower() not in raw.lower(), f"model file must not hold RFP words ({word})"
    M = CL.Learner(model)
    assert M.summary() == {"decisions": 45, "keep": 30, "drop": 15, "matrices": 1}
    # learning the same matrix again replaces its contribution
    M.learn(os.path.join(d, "Kestrel_Compliance_Matrix.xlsx"), items[:20] + items[30:40])
    assert M.summary()["decisions"] == 30
    M.learn(os.path.join(d, "Kestrel_Compliance_Matrix.xlsx"), items)
    new_keep = {"text": "The Offeror shall describe its approach to cable routing.", "lead": "", "type": "Instruction",
                "actor": "Offeror", "strength": "Mandatory", "modal": "shall", "section": "L.5", "suggest": "Keep"}
    new_drop = {"text": "The Government will provide cable routing drawings after award.", "lead": "", "type": "Information",
                "actor": "Government", "strength": "Information", "modal": "will", "section": "C.3", "suggest": "Drop"}
    pk, pd = M.p_keep(new_keep), M.p_keep(new_drop)
    assert pk > 0.8 and pd < 0.2, (pk, pd)
    assert CL.Learner.label(pk) == "Keep" and CL.Learner.label(pd) == "Drop" and CL.Learner.label(0.5) == "Review"
    agree, total, rule = CL.Learner.cross_check(items)
    assert total == 45 and agree >= 40, (agree, total, rule)
    # merge
    import app_gui as A
    files = sorted(os.listdir(RFP))
    heads = []
    real = C.extract([(f, A.typed_chunks(os.path.join(RFP, f))) for f in files], heads)
    a = [it for it in real if it["text"].startswith("(a) identify")][0]
    b = [it for it in real if it["text"].startswith("(b) describe")][0]
    n0 = len(real)
    m = C.merge_items(real, [a["id"], b["id"]])
    assert len(real) == n0 - 1 and m["text"].startswith("(a) identify") and "(b) describe" in m["text"] and b["id"] in m["notes"]
    # sources keep the path so Show page can find the file
    W = C.Matrix(os.path.join(d, "m.xlsx")); W.items = real; W.sources = [["Kestrel_RFP_Section_L_Part2.pdf", "AB", "2026-10-23", os.path.join(RFP, "Kestrel_RFP_Section_L_Part2.pdf")]]
    W.save()
    R = C.Matrix(W.path).load()
    assert R.path_of("Kestrel_RFP_Section_L_Part2.pdf").endswith("Kestrel_RFP_Section_L_Part2.pdf") and R.path_of("nope.pdf") == ""
    assert "learned" in R.items[0]
    print("complearn ok")


if __name__ == "__main__":
    run()


def run_pack():
    """Knowledge Pack carries the learning (no words) and installs add-only."""
    import app_gui as A, zipfile
    d = tempfile.mkdtemp()
    A.COMPLIANCE_LEARNED_FILE = os.path.join(d, "mine.json")
    L = CL.Learner(A.COMPLIANCE_LEARNED_FILE); L.learn(os.path.join(d, "Team_A.xlsx"), synth()); L.save()
    A.KNOWLEDGE_BACKUP_DIR = os.path.join(d, "bk"); A.KNOWLEDGE_INFO_FILE = os.path.join(d, "ki.json")
    A.DB_FILE = os.path.join(d, "db.csv"); open(A.DB_FILE, "w").write("Term,Definition,Category\n")
    A.OCR_FIXES_FILE = os.path.join(d, "fx.csv"); A.OCR_IGNORE_FILE = os.path.join(d, "ig.csv"); A.MODELS_DIR = os.path.join(d, "models")
    pack = os.path.join(d, "pack.zip")
    A.make_knowledge_pack(pack, "test")
    names = zipfile.ZipFile(pack).namelist()
    assert "knowledge/compliance_learned.json" in names, names
    other = os.path.join(d, "other.json")
    O = CL.Learner(other); O.learn(os.path.join(d, "Team_B.xlsx"), synth(10, 5)); O.save()
    A.COMPLIANCE_LEARNED_FILE = other
    rep = A.install_knowledge_pack(pack)
    assert "Compliance learning: 45 decisions added" in rep, rep
    assert CL.Learner(other).summary() == {"decisions": 60, "keep": 40, "drop": 20, "matrices": 2}
    assert "Compliance learning: 0 decisions added" in A.install_knowledge_pack(pack), "add-only: installing twice adds nothing"
    print("complearn pack ok")


if __name__ == "__main__":
    run_pack()
