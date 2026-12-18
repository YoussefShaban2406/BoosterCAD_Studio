"""Background jobs: STEP import, generation, export and the clash review run in a worker QThread so the
window stays responsive. Only one CAD job runs at a time, and the GUI thread never touches the shapes
while a job is running (OpenCascade objects are not shared between threads during a job)."""
from __future__ import annotations
import time, traceback
from PySide6 import QtCore


class _Worker(QtCore.QObject):
    done = QtCore.Signal(object, float)
    failed = QtCore.Signal(object, str)
    message = QtCore.Signal(str)

    def __init__(self, fn, args, kwargs):
        super().__init__(); self.fn, self.args, self.kwargs = fn, args, kwargs

    @QtCore.Slot()
    def run(self):
        t = time.perf_counter()
        try:
            res = self.fn(*self.args, **self.kwargs)
        except BaseException as e:          # reported to the GUI thread; the worker never dies silently
            self.failed.emit(e, traceback.format_exc()); return
        self.done.emit(res, time.perf_counter() - t)


class JobRunner(QtCore.QObject):
    """run(title, fn, *args, on_done=..., on_error=...) -> starts fn in a worker thread; started/finished signals drive the UI."""
    started = QtCore.Signal(str)
    finished = QtCore.Signal(str, bool, float)

    def __init__(self, parent=None):
        super().__init__(parent); self._thread = None; self._worker = None; self.title = None

    @property
    def busy(self): return self._thread is not None

    def run(self, title, fn, *args, on_done=None, on_error=None, **kwargs):
        if self.busy: raise RuntimeError(f"'{self.title}' is still running")
        self.title, self._on_done, self._on_error = title, on_done, on_error
        th = QtCore.QThread(); wk = _Worker(fn, args, kwargs); wk.moveToThread(th)
        th.started.connect(wk.run)
        # bound slots of this GUI-thread object: the results are delivered in the GUI thread (queued)
        wk.done.connect(self._ok); wk.failed.connect(self._bad)
        self._thread, self._worker = th, wk
        self.started.emit(title); th.start()

    @QtCore.Slot(object, float)
    def _ok(self, res, secs):
        title, cb = self.title, self._on_done
        self._cleanup(); self.finished.emit(title, True, secs)
        if cb: cb(res, secs)

    @QtCore.Slot(object, str)
    def _bad(self, exc, tb):
        title, cb = self.title, self._on_error
        self._cleanup(); self.finished.emit(title, False, 0.0)
        if cb: cb(exc, tb)

    def _cleanup(self):
        th, self._thread, self._worker = self._thread, None, None
        if th is not None: th.quit(); th.wait()

    def wait(self, ms=None):
        """Block until the running job ends (used by scripts/tests); processes queued signals."""
        from PySide6 import QtWidgets
        t0 = time.perf_counter()
        while self.busy:
            QtWidgets.QApplication.processEvents(QtCore.QEventLoop.AllEvents, 50)
            if ms is not None and (time.perf_counter() - t0) * 1000 > ms: return False
            QtCore.QThread.msleep(10)
        QtWidgets.QApplication.processEvents()
        return True
