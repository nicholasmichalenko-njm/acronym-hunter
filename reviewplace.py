"""Where a reviewer's words are in our draft (4.359.0, RL-C, open item 275; claude/stationkeeper-redlining-in-the-app-
direction-2026-11-25.md, "RL-C": "A comment made on an earlier draft is placed by its words").

Finder(texts)       the draft's paragraphs
  .place(quote)     [(paragraph, start, end)], or None when the words are gone. quote: {"words", "before", "after", "rel"}:
                    the reviewer's words, up to BESIDE letters each side of them in the copy they marked (a paragraph's end
                    is a line break), and how far into the copy they are, 0 to 1. No words: a place between two letters
alike(ours, theirs) how much of theirs is in ours, 0 to 1

Letters and digits are compared, not spaces, case or marks, so a PDF's line breaks and curly quotes do not matter. Short
words count only where the words beside them agree. Rules only (No AI); no Qt."""
import re

BESIDE = 90                                      # letters kept each side of a comment's words
NEAR = 60                                        # letters each side that are compared
ENOUGH = 10                                      # letters beside a short word that must agree
LONG = 12                                        # words this long are taken where they are the only ones


def norm(t):
    return "".join(c for c in (t or "").casefold() if c.isalnum())


def _tail(a, b):
    n = 0
    while n < min(len(a), len(b)) and a[-1 - n] == b[-1 - n]:
        n += 1
    return n


def _head(a, b):
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return n


class Finder:
    def __init__(self, texts):
        self.texts = list(texts)
        letters, self.at = [], []
        for n, t in enumerate(self.texts):
            for i, ch in enumerate(t):
                for c in ch.casefold():
                    if c.isalnum():
                        letters.append(c); self.at.append((n, i))
        self.letters = "".join(letters)

    def _starts(self, k):
        """Whether a word starts at a letter."""
        n, i = self.at[k]
        return i == 0 or not self.texts[n][i - 1].isalnum()

    def _ends(self, k):
        n, i = self.at[k]
        return i + 1 >= len(self.texts[n]) or not self.texts[n][i + 1].isalnum()

    def place(self, q):
        if not self.at:
            return None
        words, before, after = q.get("words") or "", q.get("before") or "", q.get("after") or ""
        core = norm(words)
        if not core:
            return self._between(words, before, after, q.get("rel") or 0)
        b, a = norm(before)[-NEAR:], norm(after)[:NEAR]
        first, last = next(c for c in words if c.isalnum()), next(c for c in reversed(words) if c.isalnum())
        whole_a = words[0] != first or not before[-1:].isalnum()
        whole_b = words[-1] != last or not after[:1].isalnum()
        hits, i = [], self.letters.find(core)
        while i >= 0:
            j = i + len(core)
            if (not whole_a or self._starts(i)) and (not whole_b or self._ends(j - 1)):
                hits.append((_tail(b, self.letters[max(0, i - NEAR):i]) + _head(a, self.letters[j:j + NEAR]), i, j))
            i = self.letters.find(core, i + 1)
        if not hits:
            return None
        total = len(self.letters)
        best = max(hits, key=lambda h: (h[0], -abs(h[1] / total - (q.get("rel") or 0))))
        if best[0] < min(ENOUGH, len(a) + len(b)) and not (len(hits) == 1 and len(core) >= LONG):
            return None
        if best[0] == 0 and len(hits) > 1:
            return None
        return self._spans(words, best[1], best[2])

    def _spans(self, words, i, j):
        (n1, s), (n2, e) = self.at[i], self.at[j - 1]
        e += 1
        lead = re.match(r"[\W_]*", words).group(0)            # the marks the words start and end with, where the draft has them
        trail = re.search(r"[\W_]*$", words).group(0)
        for c in reversed(lead):
            if s and self.texts[n1][s - 1] == c:
                s -= 1
            else:
                break
        for c in trail:
            if e < len(self.texts[n2]) and self.texts[n2][e] == c:
                e += 1
            else:
                break
        if n1 == n2:
            return [(n1, s, e)]
        out = [(n1, s, len(self.texts[n1]))] + [(n, 0, len(self.texts[n])) for n in range(n1 + 1, n2)] + [(n2, 0, e)]
        return [x for x in out if x[2] > x[1]]

    def _between(self, words, before, after, rel):
        """A place between two letters, or marks and pictures that stand there."""
        b, a = norm(before)[-NEAR:], norm(after)[:NEAR]
        need = min(ENOUGH, len(a) + len(b))
        if not need:
            return None
        hits = {}
        for part, off in ((b[-ENOUGH:], len(b[-ENOUGH:])), (a[:ENOUGH], 0)):
            i = self.letters.find(part) if part else -1
            while i >= 0:
                k = i + off
                hits[k] = _tail(b, self.letters[max(0, k - NEAR):k]) + _head(a, self.letters[k:k + NEAR])
                i = self.letters.find(part, i + 1)
        if not hits:
            return None
        k = max(hits, key=lambda k: (hits[k], -abs(k / len(self.letters) - rel)))
        if hits[k] < need:
            return None
        mid = re.search(r"[\W_]*$", before).group(0)
        fits = k < len(self.at) and (k == 0 or "\n" in mid or _tail(b, self.letters[:k]) < min(3, len(b)))
        if fits:                                              # counted back from the word after it
            n, s = self.at[k]
            lead = re.match(r"[\W_]*", words + after).group(0)
            for c in reversed(lead):
                if c == "\n" or not s or self.texts[n][s - 1] != c:
                    break
                s -= 1
            if "\n" in mid and "\n" not in lead:
                s = min(s, len(self.texts[n]) - len(self.texts[n].lstrip()))
        else:
            n, s = self.at[k - 1]
            s += 1
            for c in mid:
                if c == "\n" or s >= len(self.texts[n]) or self.texts[n][s] != c:
                    break
                s += 1
        e = s + len(words)
        if words and self.texts[n][s:e] != words:
            return None
        return [(n, s, e)]


def _pieces(texts, n=5):
    w = [norm(x) for t in texts for x in t.split()]
    w = [x for x in w if x]
    return {tuple(w[i:i + n]) for i in range(max(1, len(w) - n + 1))} if w else set()


def alike(ours, theirs):
    a, b = _pieces(ours), _pieces(theirs)
    return len(a & b) / len(b) if b else 0.0
