"""4.151.0 (CL1): the customer's own acronym lists come first (his words, 2026-12-07 10:48 MT: "their provided
definitions take precedence over those found in our database ... the review process in the app needs to clearly point
out that the term defintion being suggested is from the customer acronym list"). One order: the effort's list, the
customer's list, the customer's documents, the database. Each customer's-list suggestion names its list; two lists that
agree show once naming both; two that disagree need a choice; the one-click add takes a single customer-list meaning.
Fictional Kestrel terms."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import app_gui as A
import acrsuggest as AS
import acrcustlist as CL
import acrpage as P
import acrchecks as AK

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


A.set_client_lists([{"name": "Section L acronyms", "rows": [["KSE", "Kestrel Space Element"], ["TT&C", "Telemetry, Tracking and Command"],
                                                            ["GSE", "Ground Support Equipment"]]},
                    {"name": "SOW Appendix A", "rows": [["KSE", "Kestrel Space Element"], ["TT&C", "Telemetry, Tracking and Control"]]}])
findings = {
    "KSE": {"category": "Acronym (Candidate)", "custdef_all": [{"definition": "Kestrel Support Equipment", "where": "RFP p. 4"}],
            "customer_definitions": ["Kestrel Support Equipment"]},
    "TT&C": {"category": "Acronym (Candidate)"},
    "GSE": {"category": "Acronym (Candidate)"},
    "MOC": {"category": "Acronym (Candidate)", "customer_definitions": ["Mission Operations Center"],
            "custdef_all": [{"definition": "Mission Operations Center", "where": "RFP p. 9"}]},
}
A.apply_client_overlay(findings, {"db_include": {"GSE": {"definitions": ["General Systems Engineering"]}}})

s = AS.suggestions(findings["KSE"])
check("the customer's list comes before the customer's documents", [x["source"] for x in s][:2] == [CL.SOURCE, "Customer"], s)
check("two lists that agree show once, naming both", s[0]["why"] == "Customer's list: Section L acronyms and SOW Appendix A"
      and s[0]["customer"] is True and sum(1 for x in s if x["source"] == CL.SOURCE) == 1, s)
# 4.295.0 (PB-B): "Program" is a program's other documents; an effort never has one, so its own order is as before
check("the order starts with the effort's list, then the customer's list",
      [x for x in AS.ORDER if x != "Program"][:2] == ["List", "Customer's list"] and not any(x["source"] == "Program" for x in s))
g = AS.suggestions(findings["GSE"])
check("beside a customer's list the database's other meaning still shows, last",
      [(x["source"], x["definition"]) for x in g] == [(CL.SOURCE, "Ground Support Equipment"), ("This PC", "General Systems Engineering")], g)
check("a list's name for one meaning", CL.names(findings["TT&C"], "Telemetry, Tracking and Control") == ["SOW Appendix A"])
ch = CL.choice(findings["TT&C"])
check("two lists that disagree: Needs a choice, each meaning with its list",
      ch == [{"definition": "Telemetry, Tracking and Command", "lists": ["Section L acronyms"]},
             {"definition": "Telemetry, Tracking and Control", "lists": ["SOW Appendix A"]}], ch)
check("... and neither is taken on its own", findings["TT&C"]["selected_definition"].startswith("MULTIPLE"))
one = AS.one_customer(findings)
check("one click takes the single customer-list meaning and the single customer-document meaning, not a choice, not a "
      "list that the customer's documents contradict", one == ["GSE", "MOC"], one)
check("... with the customer's list's meaning", AS.customer_meaning(findings["GSE"]) == "Ground Support Equipment"
      and AS.customer_meaning(findings["MOC"]) == "Mission Operations Center")
check("a list row's meaning from the customer's list, or one that differs", CL.against(findings["GSE"], "ground support equipment") == "from"
      and CL.against(findings["GSE"], "Ground Station Equipment") == "differs" and CL.against(findings["MOC"], "x") == "")
src = P.sources(findings["KSE"], chosen="Kestrel Space Element")
check("the sources window names the list", src[0]["source"] == "The customer's list" and src[0]["lists"] == ["Section L acronyms", "SOW Appendix A"], src)

prev = {"terms": {}}
cur = {"terms": {"GSE": {"text": True, "figures": []}, "KSE": {"text": True, "figures": [], "spelled_as": ["Kestrel Support Element"]}}}
cl = {"GSE": [("Ground Support Equipment", "Customer's list: Section L acronyms")],
      "KSE": [("Kestrel Space Element", "Customer's list: Section L acronyms")]}
rows = AK.changes(prev, cur, {"KSE": "Kestrel Support Element"}, {}, cl)
new = [r for r in rows if r["kind"] == AK.NEW and r["term"] == "GSE"]
check("Changes: a New term not in the list says what the customer's list gives", new and "Customer's list: Section L acronyms gives Ground Support Equipment" in new[0]["said"], rows)
dif = [r for r in rows if r["term"] == "KSE" and r["kind"] == AK.DIFFER]
check("Changes: the list's meaning against the customer's list", dif and "Customer's list: Section L acronyms gives Kestrel Space Element" in dif[0]["said"], rows)

import acrrules
src_word = acrrules.AcronymRules._source_for(None, findings["GSE"], "Ground Support Equipment") if hasattr(acrrules, "AcronymRules") else None
if src_word is not None:
    check("the list workbook's Source says Customer's list: name", src_word == "Customer's list: Section L acronyms", src_word)
A.set_client_lists([])
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
