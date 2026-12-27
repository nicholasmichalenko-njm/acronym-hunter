"""4.356.0 (error E11): the spelling check knows common words the list left out (was, been, would, feet, online), and still
finds misspelled and British ones. Fictional content."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = tempfile.mkdtemp()
import techedit as T

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def flagged(text):
    p = [{"i": 0, "text": text, "style": "Normal", "heading": 0, "table": False, "outline": None, "list": False, "hide": [], "gaps": []}]
    out = T.review((p, {"tracked": 0, "comments": 0, "hidden": 0}), "full")
    return [f["hit"] for f in out if f["rule"] == "spelling"]


hits = flagged("The mast had been raised 40 feet and was tested online among the crews, as would be shown in the appendix.")
check("common words are not misspellings", hits == [], hits)
hits = flagged("The antenna and its propellant lines were rebuilt, and the criteria for cybersecurity has not changed upward.")
check("nor are plurals and the words of the trade", hits == [], hits)
hits = flagged("The telemtry was travelled beyond the behaviour we recieve.")
check("misspelled and British words are still found", set(hits) >= {"telemtry", "behaviour", "recieve"}, hits)
with open(os.path.join(os.path.dirname(HERE), "tools", "spelling_more.txt"), encoding="utf-8") as f:
    more = {w for line in f if not line.startswith("#") for w in line.split()}
check("every word added by hand is in the list that ships", more <= T.word_list(), sorted(more - T.word_list())[:9])
print(f"COMMON WORDS 43560 {'OK' if all(checks) else 'FAILED'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
