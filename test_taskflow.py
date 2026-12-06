import contextlib
from datetime import date, timedelta
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from analytics import summarize
from app import main
from tasks import StorageError, Tasks

class TaskFlowTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "tasks.json"
        self.store = Tasks(self.path)

    def command(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            status = main(["--data", str(self.path), *args])
        return status, output.getvalue()

    def test_task_lifecycle(self):
        self.assertEqual(self.command("add", "Draft outline")[0], 0)
        task, = self.store.load()
        self.assertEqual(self.command("update", task.id, "--title", "Revised outline", "--complete")[0], 0)
        self.assertIn("Revised outline", self.command("search", "REVISED", "--status", "done")[1])
        self.assertEqual(self.command("update", task.id, "--reopen")[0], 0)
        self.assertIsNone(self.store.load()[0].completed)
        self.assertEqual(self.command("delete", task.id)[0], 0)
        self.assertEqual(self.store.load(), [])

    def test_title_boundaries(self):
        self.assertEqual(self.command("add", "x" * 100)[0], 0)
        self.assertEqual(self.command("add", "x" * 101)[0], 1)
        self.assertEqual(self.command("add", "   ")[0], 1)
        self.assertEqual(len(self.store.load()), 1)

    def test_date_boundaries_and_clear(self):
        today = date.today()
        self.assertEqual(self.command("add", "Today", "--due", today.isoformat())[0], 0)
        self.assertEqual(self.command("add", "Yesterday", "--due", (today - timedelta(days=1)).isoformat())[0], 1)
        self.assertEqual(self.command("add", "Invalid date", "--due", "2025-02-30")[0], 1)
        task, = self.store.load()
        self.assertEqual(self.command("update", task.id, "--clear-due")[0], 0)
        self.assertIsNone(self.store.load()[0].due)

    def test_unknown_id(self):
        status, output = self.command("delete", "missing")
        self.assertEqual(status, 1)
        self.assertIn("No task found", output)

    def test_invalid_category(self):
        with self.assertRaises(SystemExit) as error:
            self.command("add", "Example", "--category", "unknown")
        self.assertEqual(error.exception.code, 2)
        self.assertFalse(self.path.exists())

    def test_damaged_file_is_preserved(self):
        self.path.write_text("invalid json", encoding="utf-8")
        with self.assertRaises(StorageError):
            self.store.load()
        status, output = self.command("add", "Example")
        self.assertEqual(status, 1)
        self.assertIn("Cannot read", output)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "invalid json")

    def test_sample_report(self):
        sample = Tasks(Path(__file__).parent / "data" / "sample.json").load()
        total, done, overdue, category, weekly = summarize(sample, "2025-03-02")
        self.assertEqual((total, done, overdue), (12, 8, 1))
        self.assertEqual(category["sum"].tolist(), [4, 2, 2])
        self.assertEqual([count for _, _, count in weekly], [1, 2, 3, 2])
        self.assertEqual(summarize(sample, "2025-02-10")[:2], (12, 2))

    def test_empty_report_generates_pdf(self):
        status, output = self.command("report", "--output", str(self.path.parent))
        self.assertEqual(status, 0)
        self.assertIn("Total: 0", output)
        self.assertTrue((self.path.parent / "completion-trend.pdf").read_bytes().startswith(b"%PDF"))


