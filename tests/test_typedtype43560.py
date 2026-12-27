"""4.356.0 (E26): "draft" typed as the type is Deliverable Draft, not a second type beside it."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import docversions as DV  # noqa: E402
import owntypes as OT  # noqa: E402
import typemarks as T  # noqa: E402

got = []


def check(what, ok, seen=""):
    got.append(bool(ok))
    print(("ok   " if ok else "FAIL ") + what + ("" if ok else f": {seen!r}"))


OT.apply(tempfile.mkdtemp())
lib = DV.Library(tempfile.mkdtemp())
for typed, key in (("draft", "draft"), ("Drafts", "draft"), ("deliverable draft", "draft"), ("customer document", "customer"), ("Redlines", "redline"),
                   ("references", "reference")):
    check(f'"{typed}" is the type the app has', T.key_for(lib, typed) == key, T.key_for(lib, typed))
check("Another name is still a type of his own", T.key_for(lib, "Draft RFP") == "own:Draft RFP", T.key_for(lib, "Draft RFP"))
OT.add("effort", "Draft")
check("A type he added himself by that name before is kept", T.key_for(lib, "draft") == "own:Draft", T.key_for(lib, "draft"))
print("test_typedtype43560:", "OK" if all(got) else "FAILED", f"({sum(got)}/{len(got)})")
sys.exit(0 if all(got) else 1)
