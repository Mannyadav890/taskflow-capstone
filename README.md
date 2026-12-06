# TaskFlow

TaskFlow is a single Python command-line application for managing tasks and reporting productivity. The bundled data is fictional. Python 3.11 or newer is recommended.

## Run locally

Open a terminal in this folder. Create an environment and install the dependencies.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py --help
```

On macOS or Linux, use `.venv/bin/python` instead. The remaining examples use `python`, which assumes your environment is active or that you substitute its executable.

```
python app.py --data data/sample.json list
python app.py --data data/sample.json search quiz --status done
python app.py --data data/sample.json report --as-of 2025-03-02 --output charts
python app.py add "Draft capstone notes" --category study --priority high
python app.py list --status open
python app.py update TASK_ID --title "Review capstone notes" --complete
python app.py update TASK_ID --reopen
python app.py delete TASK_ID
python -m unittest -v
```

Replace TASK_ID with the ID printed by add or list. Delete permanently removes the chosen task. The default working file is `data/tasks.json`. Keep sample data reproducible by using it for read-only demo commands. Full flags are available with `python app.py update --help`.

## Design

Each task has an ID, title, category, priority, creation date, optional due date, and optional completion date. A completion date means the task is done. Reopening clears it. Categories are study, work, and personal. Open tasks appear first, in high, medium, low priority order, then by nearest due date and title. Search matches title, category, or ID without regard to case. Update accepts a subset of fields and can also clear a due date.

The command line validates input and delegates to the JSON store. Changes are saved by replacing the file after writing a complete temporary copy. The file is intended for one writer at a time. Malformed file data produces an error instead of being reset. The application returns a nonzero exit code for invalid input and file errors.

## Analytics

Pandas calculates total, open, completed, overdue, and completion rate, with completion counts by category. A due date is overdue when it is earlier than the report date and the task is still open. The PDF chart uses four consecutive seven-day bins ending on the report date. The as-of date filters current records by creation and completion date. The app stores current state only, so deletions, edits, and reopening can affect reports for earlier dates.

## Evidence

[evidence/demo.txt](evidence/demo.txt) captures a sample report, real create/update/search/delete operations on a temporary file, a rejected input, and the test run. [evidence/completion-trend.pdf](evidence/completion-trend.pdf) is the generated sample chart. [evidence/capstone-report.pdf](evidence/capstone-report.pdf) summarizes design, implementation, results, and verification.

