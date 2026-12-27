"""4.354.1: the copy with words of a scanned page and the readings Verify needs are never one without the other: a reading
ended between the two (Yes to closing) left the copy without its readings, and a copy that is there is not made again."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image
import ocrpdf as O


class Ended(BaseException):
    """As skqt.closing.Cut."""


tmp = tempfile.mkdtemp()
src, folder = os.path.join(tmp, "Kestrel page.png"), os.path.join(tmp, "copies")
Image.new("RGB", (400, 300), "white").save(src)
lines = lambda _im: [(10, 10, 200, 30, "The contractor shall report.", 0.71)]  # noqa: E731
checks = []
for name in ("write", "save_readings"):
    whole = getattr(O, name)

    def ended(*a, **k):
        whole(*a, **k)
        raise Ended()
    setattr(O, name, ended)
    try:
        O.make(src, folder, lines_of=lines)
    except Ended:
        pass
    setattr(O, name, whole)
    out = O.make(src, folder, lines_of=lines)
    ok = O.readings_of(out).get("1", [{}])[0].get("text") == "The contractor shall report."
    checks.append(ok); print("PASS" if ok else "FAIL", "ended after", name, "- the next reading has the copy and its readings")
    for f in os.listdir(folder):
        os.remove(os.path.join(folder, f))
print(f"SCAN COPY 43541 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
