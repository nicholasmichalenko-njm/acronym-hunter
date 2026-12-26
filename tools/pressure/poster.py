"""The one Qt class the pressure test needs: it runs a function on the window's thread. In its own file, so the class is made
once and not inside a function (4.186.1), and Qt is read only when an app is started (drive.attach). Nothing here ships."""
from PySide6.QtCore import QObject, Signal, Slot


class Poster(QObject):
    go = Signal(object)

    @Slot(object)
    def run(self, fn):
        fn()
