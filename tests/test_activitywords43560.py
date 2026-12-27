"""4.356.0 (E16): Effort Activity says which file was added to a folder of ours, and a draft deleted or put back is of the
kind Documents, not Customer. Fictional (Kestrel)."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
import docintake as DI  # noqa: E402
import effortrec as R  # noqa: E402
import worklists as WL  # noqa: E402

got = []


def check(what, ok, seen=""):
    got.append(bool(ok))
    print(("ok   " if ok else "FAIL ") + what + ("" if ok else f": {seen!r}"))


one = DI.added_line("Our Documents", ["Kestrel Vol I.docx"])
check("One file is named", one == "Kestrel Vol I.docx added to Our Documents", one)
many = DI.added_line("Graphics", [f"fig{n}.png" for n in range(1, 7)])
check("Many are counted, with the first names", many == "6 files added to Graphics: fig1.png, fig2.png, fig3.png and 3 more", many)


class Host:
    class ws:
        root = tempfile.mkdtemp()

    @staticmethod
    def status(*_a):
        pass


from skqt import docmanage as DM  # noqa: E402
DM._log(Host, "Draft 1: deleted; in the Trash", d={"category": "ours"})
DM._log(Host, "Section L: deleted; in the Trash", d={"category": "customer"})
DM._log(Host, "Older note")
rows = [r for _day, rs in WL.activity(R.Record(Host.ws.root).data.get("timeline", [])) for r in rs]
kinds = {r[3]: r[2] for r in rows}
check("Our draft is of the kind Documents", kinds.get("Draft 1: deleted; in the Trash") == "Documents", kinds)
check("The customer's document stays Customer", kinds.get("Section L: deleted; in the Trash") == "Customer" and kinds.get("Older note") == "Customer", kinds)
print("test_activitywords43560:", "OK" if all(got) else "FAILED", f"({sum(got)}/{len(got)})")
sys.exit(0 if all(got) else 1)
