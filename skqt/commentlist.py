"""The list beside the draft on Reviewer Markups (4.359.0, RL-C, open item 275): every reviewer's comments, those on the same
words side by side, each with what can be done about it. A comment says who, which copy it came in and its date, and shows
the edit struck and red, or the note and the words it is on. Those whose words are gone from the draft are at the end.

CommentList: fill(reviews, shown), pick(id); went Signal(id); act Signal(what, id): accept, reject, done, open, who, why
Keys: Up and Down go from comment to comment, Enter shows it on the page, A accepts, R rejects, D marks done, C opens it again."""
import html

from PySide6.QtCore import QEvent, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QTextDocument
from PySide6.QtWidgets import QAbstractItemView, QFrame, QListWidget, QListWidgetItem, QStyledItemDelegate, QVBoxLayout

import reviewlist as RL
from counted import s as _pl
from saydate import day as say_day
from . import design as D
from .redlinelist import _cut

KIND = {"Strike": "Take out", "Replace": "Replace", "Insert": "Insert", "Comment": "Note"}
GONE = "Not found in this draft"
KEYS = {Qt.Key_A: "accept", Qt.Key_R: "reject", Qt.Key_D: "done", Qt.Key_C: "open"}
TIP = "Enter shows it on the page. A accepts, R rejects, D marks a note done, C opens it again."


def acts(x, state, look_only=False):
    """[(what, words)] a comment takes now."""
    if look_only:
        return []
    return {RL.OPEN: [("accept", "Accept"), ("reject", "Reject")],
            RL.TODO: [("done", "Mark Done"), ("who", x.get("owner") or "Who Does It"), ("open", "Change")],
            RL.NO: [("open", "Change")] + ([] if x.get("reason") else [("why", "Say Why")])}.get(state, [("open", "Change")])


def said(x, state):
    """A decided comment's decision in words."""
    if state == RL.NO and x.get("reason"):
        return f"Rejected: {x['reason']}"
    if state == RL.DONE and x.get("owner"):
        return f"Done, {x['owner']}"
    return "" if state == RL.OPEN else state


def came(x):
    """Which copy a comment came in: its file, its date and, when it was made on another draft, which one."""
    out = [x["copy"].get("file") or x.get("file") or "", say_day((x.get("date") or "")[:10])]
    if x.get("from"):
        out.append(f"on {x['from']}")
    return ", ".join(y for y in out if y)


def head(group):
    who = len({x["author"] for x in group})
    return f"{who} reviewers on the same words" if who > 1 else f"{len(group)} comments on the same words"


class _Row(QStyledItemDelegate):
    def card(self, x):
        t, box = D.tokens(), self.parent().box
        esc = lambda v: html.escape(_cut(v)).replace("\n", "<br>")   # noqa: E731
        red, muted, link, st = t["crit"], t["muted"], t["accent"], box.state(x)
        words = f"<span style='color:{red};text-decoration:line-through'>{esc(x['words'])}</span>"
        new = f"<span style='color:{red};text-decoration:underline'>{esc(x['new'])}</span>"
        body = {"Strike": words, "Replace": f"{words} {new}", "Insert": new}.get(x["kind"], "")
        if not body and x["words"].strip():
            body = f"<span style='color:{muted}'>{'Beside' if x.get('near') else 'On'}: {esc(x['words'])}</span>"
        if x["note"]:
            lines = html.escape(x["note"]).replace("\n", "<br>")           # a reviewer's own words are never cut short
            body += ("<br>" if body else "") + lines
        done = html.escape(said(x, st))
        links = " &nbsp;&nbsp; ".join(f"<a href='{w}:{x['id']}' style='color:{link};text-decoration:none'>{html.escape(n)}</a>" for w, n in acts(x, st, box.look_only))
        foot = " &nbsp;&nbsp; ".join(y for y in (f"<b>{done}</b>" if done else "", links) if y)
        now = x["id"] == box.now
        look = f"background-color:{t['accent_soft']}" if now else ""
        return (f"<td width='50%' style='padding:7px 10px;{look}'><a name='{x['id']}'></a><b>{html.escape(x['author'])}</b> <span style='color:{muted}'>{KIND[x['kind']]}</span><br>"
                f"<span style='color:{muted}'>{html.escape(came(x))}</span><br>{body}" + (f"<br>{foot}" if foot else "") + "</td>")

    def doc(self, i, wide):
        t, g = D.tokens(), i.data(Qt.UserRole)
        d = QTextDocument(); d.setDefaultFont(self.parent().font()); d.setDocumentMargin(2)
        if isinstance(g, str):
            d.setHtml(f"<div style='color:{t['warn']};margin:8px'><b>{html.escape(g)}</b></div>")
        else:
            top = f"<div style='color:{t['text']};margin:8px 10px 0 10px'><b>{head(g)}</b></div>" if len(g) > 1 else ""
            rows = [g[k:k + 2] for k in range(0, len(g), 2)]
            cells = "".join("<tr>" + "".join(self.card(x) for x in r) + ("<td width='50%'></td>" if len(g) > 1 and len(r) < 2 else "") + "</tr>" for r in rows)
            if len(g) == 1:
                cells = cells.replace("<td width='50%'", "<td width='100%'")
            d.setHtml(f"{top}<table width='100%' cellspacing='0' cellpadding='0' style='color:{t['text']}'>{cells}</table>")
        d.setTextWidth(wide)
        return d

    def paint(self, p, opt, i):
        t = D.tokens()
        p.save()
        p.fillRect(opt.rect, QColor(t["surface"]))
        p.setPen(QColor(t["border_soft"])); p.drawLine(opt.rect.bottomLeft(), opt.rect.bottomRight())
        p.translate(opt.rect.topLeft())
        self.doc(i, opt.rect.width()).drawContents(p, QRectF(0, 0, opt.rect.width(), opt.rect.height()))
        p.restore()

    def sizeHint(self, _opt, i):
        w = self.parent().viewport().width()
        return QSize(w, int(self.doc(i, w).size().height()) + 5)

    def hit(self, i, rect, pos):
        """(what, id) at a place of a row: a link, or "" for the comment itself."""
        g = i.data(Qt.UserRole)
        if isinstance(g, str):
            return "", ""
        d = self.doc(i, rect.width())                      # held: its layout goes with it
        at = pos - rect.topLeft()
        a = d.documentLayout().anchorAt(at.toPointF())
        if ":" in a:
            return tuple(a.split(":", 1))
        if len(g) == 1:
            return "", g[0]["id"]
        from PySide6.QtGui import QTextTable
        tb = next((f for f in d.rootFrame().childFrames() if isinstance(f, QTextTable)), None)
        c = tb.cellAt(d.documentLayout().hitTest(at.toPointF(), Qt.FuzzyHit)) if tb is not None else None
        n = c.row() * 2 + (1 if at.x() > rect.width() / 2 else 0) if c is not None and c.isValid() else 0
        return "", g[min(n, len(g) - 1)]["id"]


class _List(QListWidget):
    def __init__(self, box):
        super().__init__()
        self.box = box
        self.setItemDelegate(_Row(self)); self.setFrameShape(QFrame.NoFrame)
        self.setSelectionMode(QAbstractItemView.NoSelection); self.setMouseTracking(True)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel); self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setAccessibleName("Reviewers' comments, in page order. " + TIP)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.scheduleDelayedItemsLayout()

    def _hit(self, pos):
        i = self.indexAt(pos)
        return self.itemDelegate().hit(i, self.visualRect(i), pos) if i.isValid() else ("", "")

    def mouseMoveEvent(self, e):
        self.viewport().setCursor(Qt.PointingHandCursor if self._hit(e.position().toPoint())[0] else Qt.ArrowCursor)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            what, cid = self._hit(e.position().toPoint())
            if cid:
                self.setFocus()
                self.box.pick(cid, scroll=False)
                (self.box.act.emit(what, cid) if what else self.box.went.emit(cid))
        super().mouseReleaseEvent(e)

    def keyPressEvent(self, e):
        ids, now = self.box.order(), self.box.now
        k = ids.index(now) if now in ids else -1
        if e.key() in (Qt.Key_Down, Qt.Key_Up) and ids:
            n = min(len(ids) - 1, k + 1) if e.key() == Qt.Key_Down else max(0, k - 1)
            self.box.pick(ids[n]); self.box.went.emit(ids[n])
        elif k >= 0 and e.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.box.went.emit(now)
        elif k >= 0 and e.key() in KEYS and not e.modifiers():
            what = KEYS[e.key()]
            if what in [w for w, _n in acts(self.box.row(now), self.box.state(self.box.row(now)), self.box.look_only)]:
                self.box.act.emit(what, now)
        else:
            super().keyPressEvent(e)

    def event(self, e):
        if e.type() == QEvent.ToolTip:
            self.setToolTip(TIP)
        return super().event(e)


class CommentList(QFrame):
    went = Signal(str)
    act = Signal(str, str)

    def __init__(self):
        super().__init__()
        self.setProperty("card", "true")
        self.state, self.look_only, self.now, self.groups = RL.Reviews.state, False, "", []
        v = QVBoxLayout(self); v.setContentsMargins(1, 1, 1, 1); v.setSpacing(0)
        self.none = D.label("Nothing here.", "muted"); self.none.setContentsMargins(12, 10, 12, 10); v.addWidget(self.none)
        self.list = _List(self); v.addWidget(self.list, 1)
        self.end = D.label(""); v.addWidget(self.end, 1)

    def fill(self, groups, look_only=False):
        """groups: lists of comments (reviewlist rows), in the order to show."""
        self.groups, self.look_only = groups, look_only
        if self.now not in self.order():
            self.now = ""
        at = self.list.verticalScrollBar().value()
        self.list.clear()
        gone = False
        for g in groups:
            if g[0]["at"] is None and not gone:
                gone = True
                it = QListWidgetItem(); it.setData(Qt.UserRole, GONE); it.setData(Qt.AccessibleTextRole, GONE); self.list.addItem(it)
            it = QListWidgetItem(); it.setData(Qt.UserRole, g)
            it.setData(Qt.AccessibleTextRole, (head(g) + ". " if len(g) > 1 else "") + " ".join(self.read_out(x) for x in g))
            self.list.addItem(it)
        self.none.setVisible(not groups); self.end.setVisible(not groups); self.list.setVisible(bool(groups))
        self.list.doItemsLayout(); self.list.verticalScrollBar().setValue(at)

    def read_out(self, x):
        return f"{x['author']}, {KIND[x['kind']]}: {_cut(x['words'])} {_cut(x['new'])} {x['note']}. {said(x, self.state(x)) or RL.OPEN}."

    def order(self):
        return [x["id"] for g in self.groups for x in g]

    def row(self, cid):
        return next((x for g in self.groups for x in g if x["id"] == cid), None)

    def item_of(self, cid):
        return next((self.list.item(i) for i in range(self.list.count()) if not isinstance(self.list.item(i).data(Qt.UserRole), str)
                     and any(x["id"] == cid for x in self.list.item(i).data(Qt.UserRole))), None)

    def pick(self, cid, scroll=True):
        """Shows one comment as the one being looked at. False when it is not on the list as it is filtered."""
        it = self.item_of(cid)
        self.now = cid if it is not None else ""
        self.list.viewport().update()
        if it is not None and scroll:
            self.list.scrollToItem(it)
        return it is not None


def counted(c, who):
    """The line over the list: '7 comments from 3 reviewers, 2 to decide, 1 to do'."""
    if not c["all"]:
        return "No comments yet"
    out = [f"{c['all']} comment{_pl(c['all'])} from {who} reviewer{_pl(who)}", f"{c['open']} to decide" if c["open"] else "all decided"]
    if c["todo"]:
        out.append(f"{c['todo']} to do")
    if c["lost"]:
        out.append(f"{c['lost']} not found")
    return ", ".join(out)
