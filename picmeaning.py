"""A term's meaning written in a picture (4.351.0, SM-B, open item 273; claude/stationkeeper-acronyms-direction.md, "Suggest
Meanings"). His words, 2026-12-24 15:35 MT: "looks across the doc for definitions already near the found acronyms or terms in
the doc and images and looking for words in a row that have the first letters of an acronym found".

A picture's words are labels, not sentences: a label is often wrapped over two or three lines in its box, and the box beside it
says something else. So the reader's lines are put back into labels by where they stand, and a phrase whose first letters
are the term's (acrphrase, three letters or more) is looked for inside one label, never across two.

labels(readings) -> [(the label's words, the reader's lowest confidence in it)]; readings: [(box, text, confidence, how)]
of(readings, terms) -> {term: [{"definition", "label", "conf"}]}; terms: {term: [the meanings on his lists]}. A phrase
    written with capitals, or one of his lists' meanings
where(lines, phrase) -> [the box around each label that holds the phrase], for the Preview
read(files, texts, stop) -> [(place, readings)] of each picture the scan read in these files; no picture is read again
Measured by tools/pic_meanings.py. Rules only (No AI); nothing leaves the PC. No Qt."""
import os

import acrphrase as PH

GAP = 0.9                                                       # the space between two lines of one label, in line heights
SURE = 0.75                                                     # a label the reader was less sure of gives no meaning (acrdoubt.READ_SURE)


def _under(a, b):
    """Line b is the next line of the label that ends with line a: close under it, the same size, in the middle or at an edge."""
    (ax, ay, ar, ab), (bx, by, br, bb) = a, b
    h = min(ab - ay, bb - by)
    if h <= 0 or max(ab - ay, bb - by) > 1.7 * h or not -0.4 * h <= by - ab <= GAP * h:
        return False
    return min(abs((ax + ar) - (bx + br)) / 2, abs(ax - bx), abs(ar - br)) <= 0.6 * h


def _labels(readings):
    out = []
    for box, text, conf, *_how in sorted(readings, key=lambda r: (r[0][1], r[0][0])):
        text = " ".join(str(text).split())
        if not text:
            continue
        mine = next((x for x in out if _under(x["at"], box)), None)
        if mine is None:
            out.append({"at": box, "words": text, "conf": float(conf), "all": tuple(box)})
        else:
            a = mine["all"]
            mine.update(at=box, words=f"{mine['words']} {text}", conf=min(mine["conf"], float(conf)),
                        all=(min(a[0], box[0]), min(a[1], box[1]), max(a[2], box[2]), max(a[3], box[3])))
    return out


def labels(readings):
    return [(x["words"], x["conf"]) for x in _labels(readings)]


def of(readings, terms, sure=SURE):
    got = [(words, conf) for words, conf in labels(readings) if conf >= sure]
    known = {t: {PH._norm(m) for m in ms or ()} for t, ms in terms.items()}
    out = {}
    for t, rows in PH.of([(k, words) for k, (words, _c) in enumerate(got)], terms).items():
        mine = [{"definition": r["definition"], "label": got[r["where"]][0], "conf": got[r["where"]][1]} for r in rows
                if r["sure"] or PH._norm(r["definition"]) in known[t]]
        if mine:
            out[t] = mine
    return out


def where(lines, phrase):
    want = PH._norm(phrase)
    return [x["all"] for x in _labels(lines) if want and f" {want} " in f" {PH._norm(x['words'])} "]


def read(files, texts, stop=None):
    import app_gui as A
    import acrpropose as SM
    import picreadings as PR
    import picsure
    if not PR.rows()[1]:
        return []
    typed, out = dict(texts), []
    for volume, path in files:
        if stop is not None and stop():
            break
        if not os.path.isfile(path):
            continue
        A._typed_only.kept = True                               # the words kept with the scan; never a new read
        try:
            chunks = A.extract_chunks_from_file(path, lambda _m: None, 1, 1)
        except Exception:                                       # noqa: BLE001  its typed text is named as not read by acrpropose.read
            __import__("diag").swallowed()
            continue
        finally:
            A._typed_only.kept = False
        for lbl, text in chunks:
            at = SM.placed(volume, os.path.basename(path), lbl)
            out += [(at, rows) for rows in picsure.pictures(text, typed.get(at, ""))]
    return out
