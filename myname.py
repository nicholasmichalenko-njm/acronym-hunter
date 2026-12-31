"""The name of the person at this PC (4.378.0, D105 and D103): the one set in Settings > General > Your Name, else the
Windows login. What the app writes with a name (who added, changed, answered) asks here, so one person has one name.
Kept apart on purpose, under the login: who holds an effort open (workspace, workmode), when a person last opened an effort
(sincelast), receipts, the seal and what goes to the training team.

    put(name)     the app says the name set on this PC (at start, and when it changes)
    given()       the name set, or ""
    who()         the name set, else the Windows login

Standard library only. Nothing leaves the PC."""
import getpass

_NAME = [""]


def put(name):
    _NAME[0] = " ".join(str(name or "").split())
    return _NAME[0]


def given():
    return _NAME[0]


def who():
    return _NAME[0] or getpass.getuser()
