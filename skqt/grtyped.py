"""Words typed in a comment box and not posted (4.356.0, error E33), part of Graphics Review's window (skqt/grwin.py). They stay
in their box while the screen changes (ThreadBus.typed), and nothing that would send or close the review leaves them behind
without asking."""
import grjoin as J
import grmodel as M

from . import grdialogs as D

POST, LEAVE, BACK = "Post It", "Leave It Out", "Go Back"


class Typed:
    def post_comment(self, mid, words):
        kept = self.bus.typed.pop(mid, None)                  # first: the screen is filled again by the commit
        if self.commit(M.add_comment, self.st, self.pid, self.n_of(mid), mid, self.me, words) is None and kept:
            self.bus.typed[mid] = kept                        # refused: the words stay in the box

    def _home(self, mid, eid, pid):
        """(the review, the version the mark is on) while a comment can still be posted there, else (None, None)."""
        st = self.st if eid == self.eid else self.store.load(eid)
        p = next((x for x in M.live_pictures(st) if x["id"] == pid), None)
        home = J.home_of(p, mid) if p else None
        if home is None or M.is_resolved(M.mark(st, pid, home["n"], mid)):
            return None, None
        return st, home

    def settle(self, title, eids=None, pid=None):
        """Ask about words typed and not posted, in these efforts (or on this picture). False: Go Back."""
        for mid, (eid, at, words) in list(self.bus.typed.items()):
            if (eids is not None and eid not in eids) or (pid is not None and (eid, at) != (self.eid, pid)):
                continue
            st, home = self._home(mid, eid, at)
            if st is None:                                # closed or taken out meanwhile: the words are shown, so they can be kept
                del self.bus.typed[mid]
                D.tell(self, title, "You typed a comment and did not post it, and its thread has been closed or taken out since. You typed: " + words.strip())
                continue
            short = words.strip() if len(words.strip()) <= 80 else words.strip()[:77] + "..."
            said = D.ask(self, title, "You typed a comment on %s in %s and it is not posted: %s" % (
                J.label(st, M.mark(st, at, home["n"], mid)), M.picture(st, at)["name"], short), [POST, LEAVE, BACK])
            if said not in (POST, LEAVE):
                return False
            why = self._post_typed(st, eid, at, home["n"], mid, words) if said == POST else ""
            if why:                                       # the words stay in their box
                D.tell(self, title, "The comment could not be posted: " + why)
                return False
            self.bus.typed.pop(mid, None)
        return True

    def _post_typed(self, st, eid, pid, n, mid, words):
        """Post and save. "", or why not: the comment is then taken out again and nothing else is, because the save may
        have brought in another PC's work before it was refused."""
        cid = None
        try:
            cid = M.add_comment(st, pid, n, mid, self.me, words)
            if st is self.st:
                return self._taken(st, cid, self.save())
            self.store.save(eid, st)
            return ""
        except Exception as e:                            # whatever went wrong, typed words are not lost to it
            return self._taken(st, cid, str(e) or type(e).__name__)

    def _taken(self, st, cid, why):
        if why and cid:
            for m in (m for p in st["pics"] for v in p["versions"] for m in v["marks"]):
                m["comments"][:] = [c for c in m["comments"] if c["id"] != cid]
        return why
