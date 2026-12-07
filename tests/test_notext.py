"""LR3 (4.166.0, claude/stationkeeper-acronyms-direction.md): No text here, everywhere. Not text on a find read from a
picture puts the reading on this PC's ignored readings in pictures (ocr_ignore.csv, the Trainer's list), once; a term
with a known meaning is never put there; Take off brings it back. Without windows; fictional terms."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
from types import SimpleNamespace
import app_gui as A
import notext as NT

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
A.OCR_IGNORE_FILE = os.path.join(tmp, "ocr_ignore.csv")
A.CONFIG_DIR = tmp
check("Not text puts the reading on this PC's list", NT.add("II") and [r[0] for r in NT.rows()] == ["II"]
      and NT.rows()[0][1].startswith(NT.NOTE), NT.rows())
check("... and every later scan leaves it out at once (the reader's list in memory)", A.fold("II").strip() in A._OCR_IGNORE)
check("the same reading twice is kept once", not NT.add(" II ") and len(NT.rows()) == 1)
s = SimpleNamespace(results={"DC": {"list_definition": "Direct current"}, "~~": {}})
check("a term with a known meaning is never put there", NT.from_find(s, "DC") is False and len(NT.rows()) == 1)
check("a term with none is", NT.from_find(s, "~~") is True and len(NT.rows()) == 2)
check("Take off brings a reading back", NT.remove(["II"]) == 1 and [r[0] for r in NT.rows()] == ["~~"]
      and A.fold("II").strip() not in A._OCR_IGNORE)
check("the Trainer's own rows stay as they are", (A.write_ocr_ignore_rows([["---", "Not text, Trainer"]] + NT.rows()) or True)
      and NT.add("|") and NT.rows()[0] == ["---", "Not text, Trainer"])
sig = A.ocr_signature()
NT.add("~|~")
check("a Not text from the Acronyms page does not make kept picture text stale (the signature holds)", A.ocr_signature() == sig)
A.write_ocr_ignore_rows(NT.rows() + [["=-=", "Not text, Trainer"]]); A.refresh_ocr_ignore()
check("... a Trainer's Not text still does", A.ocr_signature() != sig)
print(f"{sum(checks)}/{len(checks)} passed")
print(f"TEST NOTEXT {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
