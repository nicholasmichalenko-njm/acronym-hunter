"""The Preview's pages already drawn this session, for any term (4.351.0). foundview._CACHE keeps a page or picture once, with
the boxes of the term it was drawn for. Another term on the same PDF page showed the first one's boxes; now its own typed
places are looked up, and the page stays where it is instead of being drawn again.

keep(cache, key, res, term)          key: (path, source label); res: foundview.read_place's answer
get(cache, key, loc, term, lock, hits) -> (picture, lines, typed hits, note) for this term, or None when it has to be read
Plain Python; nothing leaves the PC."""

MOST = 40


def keep(cache, key, res, term):
    cache[key] = tuple(res) + (term,)
    if len(cache) > MOST:
        cache.pop(next(iter(cache)))


def get(cache, key, loc, term, lock, hits):
    got = cache.get(key)
    if got is None:
        return None
    img, lines, typed, note, of = got
    if of == term or not key[0].lower().endswith(".pdf"):       # only a PDF page has typed places
        return img, lines, typed, note
    if not lock.acquire(timeout=0.1):                           # another page is being read: this one waits its turn
        return None
    try:
        mine = hits(key[0], loc, img.height(), term)
    finally:
        lock.release()
    if mine:
        return img, [], mine, note
    return (img, lines, [], note) if lines else None            # no typed place: the picture's own readings are needed
