"""TaskFlow command line entry point."""
import argparse
from datetime import date
from pathlib import Path
import sys

from tasks import CATEGORIES, PRIORITIES, StorageError, Tasks

def parser():
    root = argparse.ArgumentParser(description="Manage tasks and analyze productivity.")
    root.add_argument("--data", type=Path, default=Path("data/tasks.json"), help="JSON task file")
    actions = root.add_subparsers(dest="action", required=True)
    add = actions.add_parser("add", help="Create a task")
    add.add_argument("title")
    add.add_argument("--category", choices=CATEGORIES, default="study")
    add.add_argument("--priority", choices=PRIORITIES, default="medium")
    add.add_argument("--due", help="Due date (YYYY-MM-DD)")
    update = actions.add_parser("update", help="Edit task details or status")
    update.add_argument("id")
    update.add_argument("--title", type=str.strip)
    update.add_argument("--category", choices=CATEGORIES)
    update.add_argument("--priority", choices=PRIORITIES)
    dates = update.add_mutually_exclusive_group()
    dates.add_argument("--due")
    dates.add_argument("--clear-due", action="store_true")
    status = update.add_mutually_exclusive_group()
    status.add_argument("--complete", action="store_true")
    status.add_argument("--reopen", action="store_true")
    actions.add_parser("delete", help="Remove a task by ID").add_argument("id")
    for action in ("list", "search"):
        listing = actions.add_parser(action, help="Display matching tasks")
        if action == "search":
            listing.add_argument("query")
        listing.add_argument("--status", choices=("open", "done"))
        listing.add_argument("--category", choices=CATEGORIES)
    report = actions.add_parser("report", help="Calculate metrics and save a chart")
    report.add_argument("--as-of", default=date.today().isoformat(), help="Snapshot date (YYYY-MM-DD)")
    report.add_argument("--output", type=Path, default=Path("charts"), help="Chart folder")
    return root

def main(argv=None):
    args = parser().parse_args(argv)
    store = Tasks(args.data)
    try:
        if args.action == "add":
            task = store.add(args.title, args.category, args.priority, args.due)
            print(f"Added {task.id} | {task.title}")
        elif args.action == "update":
            fields = {key: getattr(args, key) for key in ("title", "category", "priority", "due")
                      if getattr(args, key) is not None}
            if args.clear_due:
                fields["due"] = None
            if args.complete or args.reopen:
                completion = date.today().isoformat() if args.complete else None
                if args.complete:
                    existing = next((task for task in store.load() if task.id == args.id), None)
                    if existing and existing.completed:
                        completion = existing.completed
                fields["completed"] = completion
            if not fields:
                raise ValueError("Provide at least one field or status change.")
            task = store.change(args.id, **fields)
            print(f"Updated {task.id} | {task.title}")
        elif args.action == "delete":
            task = store.change(args.id, delete=True)
            print(f"Deleted {task.id} | {task.title}")
        elif args.action in ("list", "search"):
            query = getattr(args, "query", "").strip().casefold()
            tasks = sorted(store.load(), key=lambda task: (task.completed is not None,
                           PRIORITIES.index(task.priority), task.due or "9999-12-31", task.title.casefold()))
            print("ID           | Status | Priority | Category | Due        | Title")
            count = 0
            for task in tasks:
                status = "done" if task.completed else "open"
                if (args.category and task.category != args.category) or (args.status and status != args.status):
                    continue
                if query not in f"{task.title} {task.category} {task.id}".casefold():
                    continue
                print(f"{task.id} | {status:6} | {task.priority:8} | {task.category:8} | {task.due or '-':10} | {task.title}")
                count += 1
            print(f"{count} matching task(s).")
        else:
            from analytics import report
            report(store.load(), args.as_of, args.output)
    except (ValueError, OSError, StorageError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())

