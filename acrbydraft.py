"""Changes, one draft at a time and by kind (4.179.0, step DC3 of the Acronyms drafts design; his card P3, 2026-12-11
11:15 MT: "One draft at a time, by kind").

drafts(ws) -> the volumes that have a reading, the one read last first
name(ws, volume, nums=None) -> "Draft 3" for the volume's newest reading, as Documents numbers it ("" when it is tied
    to no draft on Documents: a program, or a reading from before)
pairs(ws, volume, nums=None) -> [(words, base)] for Compare: "Draft 3 with Draft 2" (the default, base BEFORE), then
    "Draft 3 with Draft 1", ...; a reading tied to no draft reads "an earlier reading, <time>"
rows(ws, volume, base, listed, customer, custlist) -> the changes of that comparison, each with its "head", in the
    headings' order; the flags checked again join the default comparison
grouped(rows) -> [(heading, [rows])] for every heading, one with nothing included
counts(ws, listed, customer, custlist) -> {volume: how many changes its newest comparison holds}
Rules only (No AI); nothing leaves the PC."""
import acrchecks as AK
import acrflags as FL
import acrreadings as AR

FLAGS = "Flags sent to authors"
HEADS = (("New", (AK.NEW,)), ("Gone", (AK.GONE,)), ("Meaning differs", (AK.DIFFER,)), ("First use moved", (AK.MOVED,)),
         ("In a figure", (AK.ONLY_FIG, AK.FIG_CHANGED, AK.UNREAD)), (FLAGS, (FL.FIXED, FL.STILL)))
HEAD_OF = {k: h for h, kinds in HEADS for k in kinds}


def drafts(ws):
    if ws is None:
        return []
    got = [(str(h[-1].get("at", "")), v) for v in AK.volumes(ws) for h in [AK.history(ws, v)] if h]
    return [v for _at, v in sorted(got, key=lambda x: x[0], reverse=True)]


def name(ws, volume, nums=None):
    h = AK.history(ws, volume)
    return AR.draft(h[-1], AR.numbers(ws) if nums is None else nums) if h else ""


def pairs(ws, volume, nums=None):
    nums = AR.numbers(ws) if nums is None else nums
    h = AK.history(ws, volume)
    if len(h) < 2:
        return []
    cur = AR.draft(h[-1], nums) or "The newest reading"
    out = []
    for i, c in enumerate(reversed(h[:-1])):
        was = AR.draft(c, nums) or (f"an earlier reading, {AR.when(c)}" if i or c.get("version") or AR.draft(h[-1], nums)
                                    else "the one before")
        out.append((f"{cur} with {was}", AK.BEFORE if i == 0 else c.get("at", "")))
    return out


def rows(ws, volume, base=AK.BEFORE, listed=None, customer=None, custlist=None):
    got = AK.compare(ws, listed, customer, only=[volume], custlist=custlist, base=base or AK.BEFORE)
    if (base or AK.BEFORE) == AK.BEFORE:
        got += [r for r in FL.change_rows(ws) if r.get("volume") == volume]
    order = [h for h, _k in HEADS]
    for r in got:
        r["head"] = HEAD_OF.get(r["kind"], HEADS[0][0])
    return sorted(got, key=lambda r: order.index(r["head"]))          # stable: each heading keeps its lines' order


def grouped(rws):
    return [(h, [r for r in rws if r["head"] == h]) for h, _k in HEADS]


def counts(ws, listed=None, customer=None, custlist=None):
    return {v: len(rows(ws, v, AK.BEFORE, listed, customer, custlist)) for v in drafts(ws)} if ws is not None else {}
