"""Words typed in a comment box and not posted (4.356.0, error E33), part of Graphics Review's window (skqt/grwin.py). They stay
in their box while the screen changes (ThreadBus.typed), and nothing that would send or close the review leaves them behind
without asking."""
import copy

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
            del self.bus.typed[mid]
            if said == POST:
                before = copy.deepcopy(st)
                try:
                    M.add_comment(st, at, home["n"], mid, self.me, words)
                    if st is not self.st:
                        self.store.save(eid, st)
                    elif why := self.save():
                        raise OSError(why)
                except (M.Locked, M.NotAllowed, KeyError, ValueError, OSError) as e:
                    st.clear(); st.update(before)         # not posted: the words go back in the box, so they are not there twice
                    self.bus.typed[mid] = (eid, at, words)
                    D.tell(self, title, "The comment could not be posted: " + str(e))
                    return False
        return True
