"""Three looks in Word before a lost cross-reference is repaired (RF-3 of open item 270; claude/stationkeeper-cross-references-
direction.md, "Before RF-3 is built"). Run on a PC with Word: python tools/word_xref_gate.py

Each look starts from a new document made in Word itself: Table 1 to Table 3 with Word's own captions, and three
cross-references to Table 2.
  1  the caption moved (cut and pasted) with Track Changes on: where Word leaves the hidden bookmark, and what the references
     say then, and after every change is accepted
  2  Enter pressed at the start of the caption: whether the bookmark stretches, and whether setting it again on the label
     and number puts the references right
  3  the caption deleted and typed again further down: whether the references break, and whether a bookmark of the SAME
     name on the new caption puts every one of them right
Word is started for this alone, hidden, and closed; nothing is saved. LOOK lines are findings. PASS and FAIL are what the
repair depends on (2 and 3). Ends with WORD_XREF_OK or WORD_XREF_FAIL."""
import sys, traceback

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""), flush=True)


def look(name, what):
    print(f"LOOK {name}: {what}", flush=True)


def short(s):
    return repr(" ".join(str(s).replace("\r", " / ").split())[:90])


def make(word):
    """(document, the bookmark's name): three captions, then three references to Table 2."""
    d = word.Documents.Add()
    d.TrackRevisions = False
    s = word.Selection
    s.TypeText("Kestrel station plan"); s.TypeParagraph()
    for title in ("Staffing", "Antenna sites", "Pass schedule"):
        s.InsertCaption(Label="Table", Title=". " + title); s.EndKey(5); s.TypeParagraph()     # 5: to the line's end
        s.TypeText("Text under it."); s.TypeParagraph()
    for n in range(3):
        s.TypeText("As shown in ")
        s.InsertCrossReference(ReferenceType="Table", ReferenceKind=3, ReferenceItem=2, InsertAsHyperlink=True)   # 3: label and number
        s.TypeText(f", site {n + 1} is ready."); s.TypeParagraph()
    d.Bookmarks.ShowHidden = True
    names = [b.Name for b in d.Bookmarks if b.Name.startswith("_Ref")]
    assert len(names) == 1 and refs(d) == ["Table 2"] * 3, (names, refs(d))
    return d, names[0]


def refs(d, update=False):
    fs = [f for f in d.Fields if f.Type == 3]                 # 3: REF
    if update:
        d.Fields.Update()
    return [str(f.Result.Text) for f in fs]


def caption(d, title, last=False):
    ps = [p.Range for p in d.Paragraphs if title in p.Range.Text]
    return ps[-1 if last else 0]


def where(d, name):
    d.Bookmarks.ShowHidden = True
    if not d.Bookmarks.Exists(name):
        return "the bookmark is gone"
    r = d.Bookmarks(name).Range
    kinds = sorted({{1: "inserted", 2: "deleted"}.get(v.Type, str(v.Type)) for v in r.Revisions})
    return f"on {short(r.Text)}, paragraph {d.Range(0, r.Start).Paragraphs.Count}" + (f", in text marked {' and '.join(kinds)}" if kinds else "")


def label_and_number(d, para):
    """The caption's label and number: from its start to the end of its SEQ field."""
    f = next(f for f in para.Fields if f.Type == 12)          # 12: SEQ
    return d.Range(para.Start, f.Result.End + 1)


def moved(word):
    d, bm = make(word)
    try:
        d.TrackRevisions = True
        caption(d, "Antenna sites").Cut()
        at = caption(d, "Pass schedule"); at.InsertParagraphAfter()
        r = d.Range(at.End - 1, at.End - 1); r.Paste()
        look("1 moved with Track Changes on", where(d, bm))
        look("1 the references after an update", refs(d, True))
        d.TrackRevisions = False
        d.AcceptAllRevisions()
        look("1 every change accepted", where(d, bm))
        look("1 the references after an update", refs(d, True))
    finally:
        d.Close(False)


def stretched(word):
    d, bm = make(word)
    try:
        c = caption(d, "Antenna sites")
        word.Selection.SetRange(c.Start, c.Start); word.Selection.TypeParagraph()
        look("2 Enter at the caption's start", where(d, bm))
        look("2 the references after an update", [short(x) for x in refs(d, True)])
        d.Bookmarks.Add(bm, label_and_number(d, caption(d, "Antenna sites")))
        got = refs(d, True)
        check("2 the bookmark set again on the label and number puts every reference right", got == ["Table 2"] * 3, got)
    finally:
        d.Close(False)


def lost(word):
    d, bm = make(word)
    try:
        caption(d, "Antenna sites").Delete()
        look("3 the caption deleted", where(d, bm))
        look("3 the references after an update", refs(d, True))
        at = caption(d, "Pass schedule"); at.InsertParagraphAfter()
        word.Selection.SetRange(at.End - 1, at.End - 1)
        word.Selection.InsertCaption(Label="Table", Title=". Antenna sites")
        c = caption(d, "Antenna sites", last=True)
        if d.Bookmarks.Exists(bm):
            d.Bookmarks(bm).Delete()
        d.Fields.Update()
        look("3 the references with the bookmark gone", refs(d))
        d.Bookmarks.Add(bm, label_and_number(d, c))
        check("3 Word takes the hidden name back", d.Bookmarks.Exists(bm), where(d, bm))
        got = refs(d, True)
        check("3 every reference is right again, at the new number", len(got) == 3 and len(set(got)) == 1 and got[0] == label_and_number(d, c).Text, got)
    finally:
        d.Close(False)


def main():
    import win32com.client as com
    word = com.DispatchEx("Word.Application")
    try:
        word.Visible, word.DisplayAlerts = False, 0
        look("Word", word.Version)
        for f in (moved, stretched, lost):
            try:
                f(word)
            except Exception:  # noqa: BLE001  one look that stops does not end the others
                check(f"{f.__name__} could be looked at", False, traceback.format_exc(limit=3).replace("\n", " | ")[-600:])
    finally:
        word.Quit(False)
    print("WORD_XREF_OK" if all(RESULTS) else "WORD_XREF_FAIL")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
