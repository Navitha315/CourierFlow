from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path

import sqlalchemy as sa
from fastapi import FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from openpyxl import Workbook
from pydantic import BaseModel, Field

from .database import engine

app = FastAPI(title="CourierFlow")
tables = sa.MetaData()
tables.reflect(engine)
logs = tables.tables["daily_logs"]
expenses = tables.tables["expenses"]
employees = tables.tables["employees"]
categories = tables.tables["expense_categories"]


class Item(BaseModel):
    category_id: int
    paise: int = Field(gt=0, le=100_000_000)


class Entry(BaseModel):
    employee_id: int
    day: date
    distance_km: Decimal = Field(ge=0, max_digits=8, decimal_places=2)
    taken: int = Field(ge=0, le=100000)
    delivered: int = Field(ge=0, le=100000)
    items: list[Item] = Field(min_length=1, max_length=100)


@app.get("/api/options")
def options():
    with engine.connect() as db:
        return {key: [dict(r) for r in db.execute(sa.select(t).order_by(t.c.id)).mappings()]
                for key, t in [("employees", employees), ("categories", categories)]}


@app.post("/api/logs", status_code=201)
def save(entry: Entry):
    if entry.delivered > entry.taken:
        raise HTTPException(422, "Delivered exceeds covers taken")
    try:
        with engine.begin() as db:
            result = db.execute(logs.insert().values(**entry.model_dump(exclude={"items"})))
            db.execute(expenses.insert(), [
                dict(daily_log_id=result.inserted_primary_key[0], **item.model_dump())
                for item in entry.items
            ])
    except sa.exc.IntegrityError as exc:
        raise HTTPException(409, "Check for a duplicate day or unknown employee/category") from exc
    return {"pending": entry.taken - entry.delivered,
            "paise": sum(i.paise for i in entry.items)}


@app.get("/api/report")
def report(employee_id: int, day: date, excel: bool = False):
    query = (sa.select(logs.c.day, categories.c.name, expenses.c.paise)
             .select_from(expenses.join(logs).join(categories))
             .where(logs.c.employee_id == employee_id,
                    sa.extract("year", logs.c.day) == day.year,
                    sa.extract("month", logs.c.day) == day.month)
             .order_by(logs.c.day, expenses.c.id))
    with engine.connect() as db:
        name = db.scalar(sa.select(employees.c.name).where(employees.c.id == employee_id))
        if name is None:
            raise HTTPException(404, "Unknown employee")
        rows = [dict(r) for r in db.execute(query).mappings()]
    total = sum(r["paise"] for r in rows)
    if not excel:
        return {"rows": rows, "month": total,
                "today": sum(r["paise"] for r in rows if r["day"] == day)}
    book = Workbook()
    sheet = book.active
    sheet.title = day.strftime("%Y-%m")
    sheet.append(["Employee", "Date", "Category", "Amount (INR)"])
    for row in rows:
        sheet.append([name, row["day"], row["name"], row["paise"] / 100])
        for col in ("A", "C"):
            sheet[f"{col}{sheet.max_row}"].data_type = "s"
    sheet.append(["Month total", None, None, total / 100])
    for col in "ABCD":
        sheet.column_dimensions[col].width = 20
    stream = BytesIO()
    book.save(stream)
    return Response(stream.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=expenses-{employee_id}-{sheet.title}.xlsx"})


dist = Path(__file__).resolve().parents[2] / "frontend/dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
