"""Priority task queue built on the ranking helper."""

from queuekit.priority import rank


class TaskQueue:
    """A small FIFO queue that serves higher priority labels first."""

    def __init__(self):
        self._tasks = []

    def add(self, name, priority="normal"):
        """Append a task after validating its priority label."""
        rank(priority)
        self._tasks.append((name, priority))

    def pop_next(self):
        """Return the highest-priority task name, FIFO on ties."""
        if not self._tasks:
            raise IndexError("empty queue")
        best = 0
        for index in range(1, len(self._tasks)):
            if rank(self._tasks[index][1]) > rank(self._tasks[best][1]):
                best = index
        name, _ = self._tasks.pop(best)
        return name

    def pending(self):
        """Return pending task names in insertion order."""
        return [name for name, _ in self._tasks]
