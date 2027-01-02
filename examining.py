"""An exam's questions, answered by private copies of Lea on several processor cores.

One copy hears the exam's facts, each building on those before. No question teaches her anything, so
their order does not matter: further copies are loaded from what the first one heard, and each takes the
next question that is left. For a short exam, or where they cannot be made, the first copy goes on alone.
"""

from __future__ import annotations

import multiprocessing
import os
import tempfile
from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path

from lea import THREADS, Lea, same
from reckoning import result

COPIES = max(1, min(4, (os.cpu_count() or 1) // 2))  # each holds a whole brain; 6 were hardly faster
WORTH_IT = 60  # questions; for fewer the copies would take longer to wake than to answer

LONG = {"reckoned": 8}  # a task is worked out in about so many answers
SPARE = 4 * 2**30  # bytes of memory left to everything else

_twin: Lea | None = None
_stop = None


def grade(twin: Lea, task: tuple) -> dict[str, bool]:
    """Whether she has it right, by what the task measures."""
    kind, *rest = task
    if kind == "lived":
        return twin.lived_task(*rest)
    if kind == "judged":
        question, right = rest
        return {kind: twin.judges(question, twin.answer(question)) == right}
    if kind == "reckoned":
        return {kind: twin.work_out(*rest)[0] == result(*rest)}
    question, answers = rest
    said = twin.answer(question)
    return {kind: any(same(said, answer) for answer in answers)}


def copies_that_fit() -> int:
    """How many more brains the memory holds. This process has two, Lea and her first copy. Without this
    bound two trainings at once filled the machine, and the system killed what it found."""
    try:
        with open("/proc/meminfo") as info, open("/proc/self/statm") as own:
            free = next(int(line.split()[1]) * 1024 for line in info if line.startswith("MemAvailable"))
            brain = int(own.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 2
    except (OSError, StopIteration):  # not a Linux
        return COPIES
    return max(1, min(COPIES, int((free - SPARE) / brain)))


def _wake(directory: str, stop) -> None:
    global _twin, _stop
    _stop = stop
    if not stop.is_set():
        _twin = Lea.copy_of(Path(directory))


def _answer(task: tuple) -> dict[str, bool] | None:
    return None if _stop.is_set() else grade(_twin, task)


def examine(lea: Lea, told: list[tuple], tasks: list[tuple], show: Callable[[int], None]) -> list[dict]:
    """Each task's grades in their order. ``show`` hears how many facts and tasks are done; what it raises
    ends the exam."""
    twin = lea.twin()
    for done, (words, before) in enumerate(told):
        show(done)
        if not twin.holds(words, before):
            twin.hear_sentence(list(words), "exam", before)
    copies = copies_that_fit()
    if copies > 1 and sum(LONG.get(kind, 1) for kind, *_ in tasks) >= WORTH_IT:
        try:
            return _side_by_side(twin, tasks, copies, lambda done: show(len(told) + done))
        except (BrokenProcessPool, OSError) as error:  # out of memory, say: then one after the other
            print(f"Die Prüfung läuft auf einem Kern weiter: {error}", flush=True)
    out = []
    for done, task in enumerate(tasks):
        show(len(told) + done)
        out.append(grade(twin, task))
    return out


def _side_by_side(twin: Lea, tasks: list[tuple], copies: int,
                  show: Callable[[int], None]) -> list[dict]:
    context = multiprocessing.get_context("spawn")  # a server with threads must not fork
    stop, mine = context.Event(), {name: os.environ.get(name) for name in THREADS}
    pool = None
    with tempfile.TemporaryDirectory(prefix="lea-exam-") as folder:
        twin.save_copy(Path(folder))
        try:
            os.environ |= dict.fromkeys(THREADS, "1")  # read by each copy as it wakes
            pool = ProcessPoolExecutor(min(copies, len(tasks)), context, _wake, (folder, stop))
            waiting = futures = [pool.submit(_answer, task) for task in tasks]
            while waiting:
                finished, waiting = wait(waiting, timeout=0.5, return_when=FIRST_COMPLETED)
                for future in finished:
                    future.result()
                show(len(tasks) - len(waiting))
            return [future.result() for future in futures]
        finally:
            stop.set()
            if pool is not None:
                pool.shutdown(wait=True, cancel_futures=True)
            for name, value in mine.items():
                os.environ.pop(name, None) if value is None else os.environ.update({name: value})
