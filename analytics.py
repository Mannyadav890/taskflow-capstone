"""Pandas summaries and a vector chart for the report command."""
from dataclasses import asdict
from datetime import timedelta

import pandas as pd
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.graphics import renderPDF
from reportlab.lib import colors

from tasks import CATEGORIES, parse_date

def summarize(tasks, as_of):
    end = parse_date(as_of)
    start = end - timedelta(days=27)
    columns = ["created", "completed", "due", "category"]
    frame = pd.DataFrame([asdict(task) for task in tasks], columns=columns)
    frame = frame[frame["created"].fillna("").le(as_of)].copy()
    frame["done"] = frame["completed"].notna() & frame["completed"].fillna("").le(as_of)
    overdue = ~frame["done"] & frame["due"].notna() & frame["due"].fillna(as_of).lt(as_of)
    category = frame.groupby("category")["done"].agg(["size", "sum"]).reindex(CATEGORIES, fill_value=0)
    weekly = []
    for week in range(4):
        left = (start + timedelta(days=week * 7)).isoformat()
        right = (start + timedelta(days=week * 7 + 6)).isoformat()
        count = (frame["done"] & frame["completed"].fillna("").between(left, right)).sum()
        weekly.append((left, right, int(count)))
    return len(frame), int(frame["done"].sum()), int(overdue.sum()), category, weekly

def chart(weekly):
    drawing = Drawing(500, 221)
    teal = colors.HexColor("#087E82")
    ink = colors.HexColor("#26374A")
    drawing.add(String(0, 202, "Tasks completed by seven-day period", fontName="Helvetica-Bold", fontSize=15, fillColor=ink))
    drawing.add(String(0, 180, "Completed tasks (count)", fontSize=10, fillColor=ink))
    maximum = max(row[2] for row in weekly)
    step = max(1, (maximum + 3) // 4)
    ceiling = 4 * step
    for tick in range(0, ceiling + 1, step):
        y = 52 + tick * 112 / ceiling
        drawing.add(Line(38, y, 493, y, strokeColor=colors.HexColor("#D4DEE7")))
        drawing.add(String(31, y - 3, str(tick), fontSize=9, textAnchor="end", fillColor=ink))
    for index, (left, right, count) in enumerate(weekly):
        x = 92 + 114 * index
        height = 112 * count / ceiling
        if count:
            drawing.add(Rect(x - 27, 52, 54, height, fillColor=teal, strokeColor=None))
        drawing.add(String(x, 57 + height, str(count), fontSize=10, textAnchor="middle", fillColor=ink))
        label = f"{parse_date(left):%d %b} - {parse_date(right):%d %b}"
        drawing.add(String(x, 35, label, fontSize=9, textAnchor="middle", fillColor=ink))
    drawing.add(String(266, 14, "Completion date range (inclusive)", fontSize=10, textAnchor="middle", fillColor=ink))
    return drawing

def report(tasks, as_of, output):
    total, done, overdue, categories, weekly = summarize(tasks, as_of)
    rate = done / total if total else 0
    path = output / "completion-trend.pdf"
    output.mkdir(parents=True, exist_ok=True)
    renderPDF.drawToFile(chart(weekly), str(path), "TaskFlow completion trend")
    print(f"Snapshot {as_of}")
    print(f"Total: {total} | Completed: {done} | Open: {total - done} | Overdue: {overdue} | Completion rate: {rate:.1%}")
    for name, row in categories.iterrows():
        print(f"{name}: {row['sum']}/{row['size']} completed")
    for left, right, count in weekly:
        print(f"{left} to {right}: {count} completed")
    peak = max(count for _, _, count in weekly)
    if peak:
        leaders = sum(count == peak for _, _, count in weekly)
        print(f"Peak: {peak} completions in {leaders} period(s).")
    else:
        print("No completions in the latest 28-day window.")
    print(f"Chart: {path}")

