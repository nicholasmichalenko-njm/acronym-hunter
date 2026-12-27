"""4.356.0 (E14): a window opened and closed by the person within its first seconds is a good start. Two of them in a row
made the third a safe start."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import supportfile as SF  # noqa: E402

got = []


def check(what, ok, seen=""):
    got.append(bool(ok))
    print(("ok   " if ok else "FAIL ") + what + ("" if ok else f": {seen!r}"))


d = tempfile.mkdtemp()
said = []
for _ in range(4):
    said.append(SF.begin(d))
    SF.ended(d)
check("Opened and closed at once, four times: never a safe start", not any(said), said)
d = tempfile.mkdtemp()
said = [SF.begin(d) for _ in range(4)]
check("Four starts that never came up: a safe start is still offered", any(said), said)
print("test_quickclose43560:", "OK" if all(got) else "FAILED", f"({sum(got)}/{len(got)})")
sys.exit(0 if all(got) else 1)
