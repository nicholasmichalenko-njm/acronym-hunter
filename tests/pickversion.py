"""4.234.0 (step NR1, call b): a file that looks like a document already here is planned as a new document, and making
it that document's next version is the person's pick on its Add documents row. Older tests that add an amendment by
likeness make that pick here, as he would."""
import docversions as DV


def picked(plan):
    """Each entry whose closest document is a strong match becomes its next version, as his pick on the row would."""
    for e in plan:
        b = e.get("best")
        if e.get("choice") == "new" and b and DV.Library.band(b[1]) == "strong":
            e["choice"], e["doc"] = "version", b[0]["id"]
    return plan


def all_on(ws, tool="acronyms"):
    """4.235.0 (NR2, his card N1): a tool reads only the documents on its own list. Older tests that read every
    document its type suggests put them all on the list first, as he would by picking each."""
    import toollists as TL
    lib = DV.Library(ws.p("documents")).load()
    return TL.add(ws, tool, [d["id"] for d in TL.suggested(ws, lib, tool)])
