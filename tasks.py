"""Task validation and single-writer JSON storage."""
from dataclasses import dataclass, replace
from datetime import date
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

CATEGORIES = ("study", "work", "personal")
PRIORITIES = ("high", "medium", "low")

class StorageError(Exception):
    """The task file could not be safely read or written."""

def parse_date(value):
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Dates must use YYYY-MM-DD.")
    return parsed

@dataclass(frozen=True)
class Task:
    id: str
    title: str
    category: str
    priority: str
    created: str
    due: str | None = None
    completed: str | None = None

    def __post_init__(self):
        if not isinstance(self.id, str) or len(self.id) != 12:
            raise ValueError("Invalid task ID.")
        if not isinstance(self.title, str) or not 1 <= len(self.title.strip()) <= 100 or not self.title.isprintable():
            raise ValueError("Title must contain 1 to 100 printable characters.")
        if self.category not in CATEGORIES or self.priority not in PRIORITIES:
            raise ValueError("Unknown category or priority.")
        created = parse_date(self.created)
        if self.due is not None and parse_date(self.due) < created:
            raise ValueError("Due date cannot precede creation.")
        if self.completed is not None and not created <= parse_date(self.completed) <= date.today():
            raise ValueError("Completion must be between creation and today.")

class Tasks:
    def __init__(self, path):
        self.path = Path(path)

    def load(self):
        try:
            rows = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(rows, list):
                raise ValueError("Expected a JSON list.")
            tasks = [Task(**row) for row in rows]
            if len({task.id for task in tasks}) != len(tasks):
                raise ValueError("Duplicate task IDs.")
            return tasks
        except FileNotFoundError:
            return []
        except (OSError, ValueError, TypeError) as error:
            raise StorageError(f"Cannot read {self.path}: {error}") from error

    def save(self, tasks):
        from dataclasses import asdict
        temp = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, delete=False) as handle:
                temp = Path(handle.name)
                json.dump([asdict(task) for task in tasks], handle, ensure_ascii=False, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            temp.replace(self.path)
        except OSError as error:
            raise StorageError(f"Cannot save {self.path}: {error}") from error
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)

    def add(self, title, category, priority, due=None):
        tasks = self.load()
        task_id = uuid4().hex[:12]
        while any(task.id == task_id for task in tasks):
            task_id = uuid4().hex[:12]
        task = Task(task_id, title.strip(), category, priority, date.today().isoformat(), due)
        self.save([*tasks, task])
        return task

    def change(self, task_id, *, delete=False, **fields):
        tasks = self.load()
        for index, task in enumerate(tasks):
            if task.id == task_id:
                if delete:
                    tasks.pop(index)
                else:
                    task = tasks[index] = replace(task, **fields)
                self.save(tasks)
                return task
        raise ValueError(f"No task found with ID {task_id}.")

