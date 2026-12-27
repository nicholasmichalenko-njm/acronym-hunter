"""4.356.0: a file that is already today's working copy is told as that, not sent to Shred to be read. Fictional (Kestrel)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import redlineprep as RP  # noqa: E402

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


words = "The Word file is already a prepared copy of today: pick the file it was made from."
check("a working copy is told as one, with no word of Shred", RP.told(RP.Told(words)) == words, RP.told(RP.Told(words)))
text = open(RP.__file__, encoding="utf-8").read()
check("only a picture not read yet is a plain ValueError", all("has not been read yet" in x for x in text.split("raise ValueError(")[1:]))
check("a picture with no words yet is still sent to Shred", RP.told(ValueError("This picture has not been read yet.")).endswith("Read its pages in Shred first."))
print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
