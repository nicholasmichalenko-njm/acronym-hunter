"""4.356.0 (error E24): which of a document's lines hold every word searched for (the search box on Documents). A line of a
scanned page often ends in the middle of a sentence, so a line that runs on is read with the next one. When the kept text
has nothing, the words Shred shows of the file are searched."""
MOST = 3          # lines shown under a document


def lines(low, words, more=None):
    """[(line number, line)], at most MOST. low: the document's lines; words: in small letters; more: Shred's lines."""
    hits = []
    for i, x in enumerate(low):
        here, after = x.lower(), low[i + 1].lower() if i + 1 < len(low) else ""
        if all(w in here for w in words):
            hits.append((i, x))
        elif after and x.rstrip()[-1:] not in ".!?:;" and not all(w in after for w in words) \
                and all(w in here + " " + after for w in words):
            hits.append((i, x.rstrip() + " " + low[i + 1].lstrip()))
        if len(hits) >= MOST:
            return hits
    return hits or [(i, x) for i, x in enumerate(more or ()) if all(w in x.lower() for w in words)][:MOST]


def own(more, docs):
    """more without the file names two documents share: Shred knows a file by its name alone, so its words could be the other's."""
    if not more:
        return {}
    names = [n for d in docs for n in {(v.get("file") or "").lower() for v in d["versions"]}]
    return {f: said for f, said in more.items() if names.count(f.lower()) < 2}
