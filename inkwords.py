"""Which ink is which word, when a reading and its line do not match word for word (4.383.0, open item D118 (1)).

The reader can leave a word out of a line ("GAP um" for a line that says GAP, a sign, 12 and a unit) or the line's gaps can be
too close to tell apart (small lettering). inkbox then cut the line at its widest gaps, or by letter counts, and an outline
took in the sign beside the word or began words too early. fit() lines the reading's words up with the ink's own words by
how wide each should be: an ink word with no word in the reading is passed over. Rules only; nothing leaves the PC."""
from functools import lru_cache
from math import log

_THIN = {c: 0.42 for c in ".,;:'\"!|()[]{}iljI\u2019"}
_THIN.update({c: 0.5 for c in "ftr-/"})
GOOD = 0.28              # a word's ink is as wide as the word: within about a third
PASSED, AT_END = 0.3, 0.9    # what it costs to pass over an ink word; more at either end, as the reader's box begins and ends on a word
UNSEEN = 1.2                 # ... to find no ink for a word


def _wide(word):
    return sum(_THIN.get(c, 1.25 if c in "MWmw@" else 0.82 if c.islower() or c.isdigit() else 1.0) for c in word)


def words_of(runs, tall):
    """The ink's own words: runs of ink with a gap between them that no two letters of this size have."""
    out = []
    for a, e in runs:
        if out and a - out[-1][1] < max(2.0, 0.24 * tall):
            out[-1] = (out[-1][0], e)
        else:
            out.append((a, e))
    return out


def _off(width, word, one):
    return abs(log(max(1, width) / (one * _wide(word))))


def _scales(tall):
    """(pixels to a letter's width, what that costs): most lettering is about as wide as it is tall."""
    return [(tall * k / 100, 0.5 * abs(log(k / 95))) for k in range(65, 130, 5)]


def _heavy(word):
    return 1 + min(len(word), 6) / 3


def cost(segs, words, tall, ink):
    """How badly these pieces of ink, one for each word, go with the words' own widths, and what they join."""
    joined = sum(_join(q[0] - p[1], tall) for p, q in zip(ink, ink[1:]) if any(a <= p[0] and q[1] <= e for a, e in segs))
    return joined + min(c + sum(_off(e - a, w, one) * _heavy(w) for (a, e), w in zip(segs, words)) for one, c in _scales(tall))


def _join(gap, tall):
    """What it costs to take two pieces of ink for one word: little where the gap is hardly one, more as it is a space."""
    return max(0.02, 1.2 * (gap / tall - 0.22))


def _match(ink, words, one, tall):
    """(cost, [(start, end) or None for each word]) at a letter width of one pixels."""
    n, m = len(ink), len(words)
    best = [[(1e9, ())] * (m + 1) for _ in range(n + 1)]
    best[0][0] = (0.0, ())
    for i in range(n + 1):
        for j in range(m + 1):
            c, got = best[i][j]
            if c >= 1e9:
                continue
            for k in range(1, min(8, n - i) + 1):                  # words left out together are likelier than here and there
                over = c + (PASSED + 0.1 * (k - 1) if 0 < j < m else AT_END * k)
                if over < best[i + k][j][0]:
                    best[i + k][j] = (over, got)
            if j < m and c + UNSEEN < best[i][j + 1][0]:
                best[i][j + 1] = (c + UNSEEN, got + (None,))
            joined = 0.0
            for k in range(1, 4):
                if j >= m or i + k > n:
                    break
                a, e = ink[i][0], ink[i + k - 1][1]
                joined += _join(ink[i + k - 1][0] - ink[i + k - 2][1], tall) if k > 1 else 0
                off = _off(e - a, words[j], one)
                now = c + off * _heavy(words[j]) + joined
                if now < best[i + k][j + 1][0]:
                    best[i + k][j + 1] = (now, got + ((a, e, off),))
    return best[n][m]


@lru_cache(maxsize=256)
def _best(ink, words, tall):
    """(cost, a place for each word) at the letter width that goes best. Kept: every find of a line asks for the same."""
    return min(((c + more, got) for one, more in _scales(tall) for c, got in [_match(ink, words, one, tall)]), key=lambda x: x[0])


def fit(runs, words, tall, first, last, segs=None):
    """The ink of each of the reading's words, or None when the words first to last do not sit surely on any, or when segs
    (a piece of ink for each word, cut at the widest gaps) goes with the words as well."""
    ink = words_of(runs, tall)
    if not ink or len(ink) > 60 or len(words) > 40 or segs is not None and len(ink) == len(words):
        return None
    had = cost(segs, words, tall, ink) if segs is not None else 1e9
    if had < 0.1 * len(words):
        return None
    best, got = _best(tuple(ink), tuple(words), tall)
    if best >= min(had, 1e9) or any(got[i] is None or got[i][2] > GOOD for i in range(first, last + 1)):
        return None
    return [g[:2] if g else None for g in got]
