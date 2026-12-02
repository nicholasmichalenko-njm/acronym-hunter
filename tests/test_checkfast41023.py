"""4.102.3 (open item B23, first of its fix releases): the text check after a read is fast for a large document.
Before, textcheck.check looked through every word of the file once for each line that reads as a heading, and through
every earlier place a sentence's first word stands once for each sentence, so its time grew with the square
of the document: 28 to 50 s for a 300-page Section L of 7,500 pieces. Now a line's words are found by the line, and a
sentence by the rarest pair of words in it, each place looked at once. What the check finds is the same, word for
word: held here against the check as it was in 4.102.2, kept below. Fictional content (Kestrel)."""
import collections, os, random, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.setdefault("AH_OCR_ENGINE", "tesseract")
import app_gui as A, compliance as C, textcheck as T, pdfmini

SUBJ = ["thermal design", "power system", "attitude control", "command and data handling", "structure", "propulsion",
        "ground segment", "mission assurance", "systems engineering", "integration and test", "risk management",
        "configuration management", "staffing plan", "quality program", "schedule", "subcontract management"]
VERB = ["describe", "provide", "identify", "demonstrate", "explain", "submit", "address", "document"]
TAIL = ["including analysis methods and margins", "for each requirement in Section C", "with supporting rationale",
        "and the associated verification approach", "consistent with the Statement of Work", "and any assumptions made",
        "for the Kestrel spacecraft bus", "through launch"]
LIMIT = 2.0                                           # seconds of this process's own work for one check of 200 pages
WHO = ["The Offeror shall", "The offeror shall", "Proposals shall", "The Government will", "The Contractor shall"]


def numbered(pages, rnd):
    """Every line starts with its paragraph number (L.4.12 The Offeror shall ...), as an instructions section does."""
    out = []
    for p in range(pages):
        page = [f"L.{1 + p // 6} {rnd.choice(SUBJ).upper()}"] if p % 6 == 0 else []
        page += [(f"L.{1 + p // 6}.{k + 1} {rnd.choice(WHO)} {rnd.choice(VERB)} the {rnd.choice(SUBJ)} {rnd.choice(TAIL)}")[:104] + "."
                 for k in range(26)]
        out.append(page)
    return out


def plain(pages, rnd):
    """Sentences with no number in front, most starting with the same few words."""
    return [[f"{rnd.choice(WHO)} {rnd.choice(VERB)} the {rnd.choice(SUBJ)} for item {p * 26 + k} {rnd.choice(TAIL)}."[:104]
             for k in range(26)] for p in range(pages)]


def repeated(pages, rnd):
    """The same few sentences said again on every page, with one line of the page's own."""
    said = ["The Offeror shall comply with the Kestrel security plan at all times.",
            "Proposals shall be submitted through the Kestrel portal.", "The Government will not return any volume."]
    return [[said[k % 3] for k in range(24)] + [f"The Contractor shall {rnd.choice(VERB)} the {rnd.choice(SUBJ)} for page {p}."]
            for p in range(pages)]


def write(path, pages):
    """A PDF, or a Word file (.docx), where a line said on every page is not taken for a header and is all text."""
    if path.endswith(".pdf"):
        return pdfmini.write(path, pages, size=9, lead=13)
    import docxw
    d = docxw.Doc()
    for page in pages:
        for line in page:
            d.para(line)
    d.save(path)
    return path


def read(path):
    ch = A.typed_chunks(path)
    heads = []
    return C.extract([(os.path.basename(path), ch)], heads), heads


def check_4_102_2(path, items, headings=()):
    """textcheck.check as it was in 4.102.2, line for line (less the reader's own count): what the faster check must give."""
    raw = T.content_text(path)
    seq, lines = T._seq(raw)
    words_ = [w for w, *_ in seq]
    n = len(words_)
    cover = [0] * n
    at = collections.defaultdict(list)
    for i, w in enumerate(words_):
        at[w].append(i)

    def mark(ws, val, split=True):
        if not ws:
            return False
        if split and not _mark_exact(ws, val) and len(ws) > 6:
            for k in range(0, len(ws), 4):
                piece = ws[k:k + 6]
                if len(piece) >= 4:
                    mark(piece, val, split=False)
            return True
        return _mark_exact(ws, val) if not split else True

    def _mark_exact(ws, val):
        best = None
        for p in at.get(ws[0], ()):
            if words_[p:p + len(ws)] == ws:
                if any(c == 0 for c in cover[p:p + len(ws)]):
                    best = p
                    break
                best = p if best is None else best
        if best is None:
            return False
        for k in range(best, best + len(ws)):
            if cover[k] == 0:
                cover[k] = val
        return True

    for li, (where, text, _n) in enumerate(lines):
        if text and T._looks_heading(text):
            for k, (_w, l2, _s, _e) in enumerate(seq):
                if l2 == li and cover[k] == 0:
                    cover[k] = 2
    for it in items:
        mark(T.line_words(it.get("orig_text") or it.get("text") or ""), 1)
    titles = set()
    for it in items:
        titles.add(((it.get("section") or "") + " " + (it.get("section_title") or "")).strip())
    for h in headings:
        titles.add(((h.get("num") or "") + " " + (h.get("title") or "")).strip())
    for t in titles:
        mark(T.line_words(t), 2)
    out_lines, missing = [], 0
    by_line = collections.defaultdict(list)
    for k, (w, li, s0, e0) in enumerate(seq):
        by_line[li].append((k, w, s0, e0))
    bank = "|" + "|".join(" " + " ".join(T.line_words(it.get("orig_text") or it.get("text") or "")) + " " for it in items) + "|"
    for li, ks in by_line.items():
        gap = [k for k, *_x in ks if cover[k] == 0]
        if gap and (" " + " ".join(words_[k] for k in gap) + " ") in bank:
            for k in gap:
                cover[k] = 1
    for li, (where, text, nline) in enumerate(lines):
        ks = by_line.get(li, [])
        gap = [(k, w, s0, e0) for k, w, s0, e0 in ks if cover[k] == 0]
        real = [g for g in gap if g[1] not in T.TRIVIAL and not (len(g[1]) == 1 and g[1].isalpha())]
        if real and len(ks) == 1 and len(gap) == 1 and gap[0][1].isdigit() and len(gap[0][1]) <= 4:
            real = []
        if real:
            missing += len(real)
            out_lines.append((where, (nline.strip() if len(gap) == len(ks) else nline[gap[0][2]:gap[-1][3]].strip()), "missing"))
        elif ks and all(cover[k] == 2 for k, *_ in ks):
            out_lines.append((where, text, "heading"))
    trivial_gaps = sum(1 for k, (w, *_x) in enumerate(seq) if cover[k] == 0) - missing
    counted = n - trivial_gaps
    return {"file": os.path.basename(path), "words": counted, "in_review": sum(1 for c in cover if c == 1),
            "in_headings": sum(1 for c in cover if c == 2), "missing": missing, "lines": out_lines,
            "pct": 100.0 if not counted else round(100.0 * (counted - missing) / counted, 1)}


def worn(items, rnd):
    """The review as it gets in use: some sentences gone, some with a word changed, dropped or added, some said twice,
    some joined with the next, the order shuffled a little."""
    out = []
    for it in items:
        it = dict(it); r = rnd.random(); ws = (it.get("text") or "").split()
        if r < 0.08:
            continue
        if r < 0.16 and len(ws) > 4:
            ws[rnd.randrange(len(ws))] = "kestrel"
        elif r < 0.22 and len(ws) > 4:
            del ws[rnd.randrange(len(ws))]
        elif r < 0.27:
            ws.insert(rnd.randrange(len(ws) + 1), "also")
        elif r < 0.31 and out:
            ws = (out[-1].get("text") or "").split() + ws
        it["text"] = " ".join(ws); it.pop("orig_text", None)
        out.append(it)
        if r > 0.95:
            out.append(dict(it))
    for _ in range(len(out) // 10):
        a, b = rnd.randrange(len(out)), rnd.randrange(len(out)); out[a], out[b] = out[b], out[a]
    return out


def run():
    d = tempfile.mkdtemp()
    S = os.path.join(A.BASE_DIR, "test_samples")
    # 1. the same result as 4.102.2, on the sample files and on made documents, with the review whole and worn
    same = 0
    files = [os.path.join(S, "rfp", "Kestrel_RFP_Sections_C_L_M.docx"), os.path.join(S, "rfp", "Kestrel_RFP_Section_L_Part2.pdf"),
             os.path.join(S, "Kestrel_Large_Briefing.pptx"), os.path.join(S, "Kestrel_Program_Manual.pdf"),
             os.path.join(S, "Kestrel_Technical_Volume.docx")]
    SHAPES = (("numbered", numbered, ".pdf"), ("plain", plain, ".pdf"), ("repeated", repeated, ".pdf"), ("repeated", repeated, ".docx"))
    for name, make, ext in SHAPES:
        for seed in (3, 4):
            files.append(write(os.path.join(d, f"{name}_{seed}{ext}"), make(14, random.Random(seed))))
    for f in files:
        items, heads = read(f)
        rnd = random.Random(len(items))
        for rows, hs in ((items, heads), (worn(items, rnd), heads), (worn(items, rnd), []), (items[: len(items) // 2], heads[:1]),
                         ([], heads), ([], [])):
            want = check_4_102_2(f, rows, hs)
            got = T.check(f, rows, hs)
            assert got == want, (os.path.basename(f), len(rows), {k: (got[k], want[k]) for k in want if k != "lines" and got[k] != want[k]},
                                 [x for x in got["lines"] if x not in want["lines"]][:3], [x for x in want["lines"] if x not in got["lines"]][:3])
            same += 1
    # the reader's own count is still given when the reader's text is passed
    f = files[1]; ch = A.typed_chunks(f); heads = []; items = C.extract([(os.path.basename(f), ch)], heads)
    assert T.check(f, items, heads, ch)["reader_missing"] == 0
    # 2. a large document is checked in a second or two of work, whatever its sentences start with and however often
    # it says the same thing (4.102.2, 200 pages: numbered 25 s, plain 6 s, in the cloud)
    took = {}
    for name, make, ext in SHAPES:
        if (name, ext) == ("repeated", ".pdf"):
            continue                                  # the lines said on every page of a PDF are set aside: little is left
        f = write(os.path.join(d, f"big_{name}{ext}"), make(200, random.Random(11)))
        items, heads = read(f)
        assert len(items) >= 2000, (name, len(items))
        T.content_text(f)                             # the file's own read is kept after the first time, as after a read in the app
        for rows in (items, worn(items, random.Random(7))):
            t = time.process_time()
            r = T.check(f, rows, heads)
            took[name, len(rows)] = round(time.process_time() - t, 2)
            assert r["words"] > 30000, (name, r["words"])
    slow = {k: v for k, v in took.items() if v > LIMIT}
    assert not slow, f"the text check took more than {LIMIT} s of work for a 200-page document: {slow} (all: {took})"
    print(f"checkfast ok: {same} results the same as 4.102.2; 200 pages checked in {took}")


if __name__ == "__main__":
    run()
