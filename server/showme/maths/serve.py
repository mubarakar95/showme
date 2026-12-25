"""answer() for a server: in processes of its own, which are stopped when a question takes too long. Some problems keep a computer
algebra system busy for hours, and a thread can't be stopped."""
from __future__ import annotations

import multiprocessing as mp
import queue

LIMIT = 10.0            # seconds
START = 30.0            # more for the first question of a process, which has to import SymPy
WORKERS = 2
SLOW = "That one takes too long to work out exactly. Try a simpler one, or one part of it."
BUSY = "Many people are asking at the moment. Try again in a few seconds."


def _run(pipe) -> None:
    from .howto import answer
    pipe.send("ready")
    while True:
        try:
            pipe.send(answer(pipe.recv()))
        except EOFError:
            return


class Worker:
    def __init__(self):
        self.process = None

    def _start(self) -> bool:
        ctx = mp.get_context("spawn")
        self.pipe, theirs = ctx.Pipe()
        self.process = ctx.Process(target=_run, args=(theirs,), daemon=True)
        self.process.start()
        theirs.close()
        return self.pipe.poll(START) and self.pipe.recv() == "ready"

    def stop(self) -> None:
        if self.process:
            self.process.kill()
            self.process.join()
            self.pipe.close()
        self.process = None

    def ask(self, question: str, limit: float) -> dict | None:
        """None when it took too long, or the process died."""
        try:
            if (self.process is None or not self.process.is_alive()) and not self._start():
                raise EOFError
            self.pipe.send(question)
            if self.pipe.poll(limit):
                return self.pipe.recv()
        except (EOFError, OSError):
            pass
        self.stop()
        return None


_free: queue.Queue = queue.Queue()
for _ in range(WORKERS):
    _free.put(Worker())


def ask(question: str, limit: float = LIMIT) -> dict:
    try:
        w = _free.get(timeout=limit)
    except queue.Empty:
        return {"say": BUSY, "work": None, "topics": []}
    try:
        got = w.ask(question[:500], limit)
    finally:
        _free.put(w)
    if got is None:
        from .topics import search
        return {"say": SLOW, "work": None, "topics": search(question[:500])}
    return got
