# CourierFlow

A courier branch can record a delivery run, review expenses and export an employee's monthly totals to Excel. This prototype uses fictional employees. Keep employee data and office workbooks out of this public repository.

## Try it

Choose Demo A, enter 65 km, 50 covers taken and 45 delivered. Add ₹200 petrol and ₹100 lunch, then confirm. Expect 5 pending and ₹300 for the day. Change the date to view another month. Download Excel exports the selected employee's entire month.

Speech is optional. In a supported browser on HTTPS or localhost, choose English or Tamil and try “petrol 200 lunch 100” or “பெட்ரோல் 200 மதிய உணவு 100”. The parser expects a recognized label followed by digits. Check every field. Audio may go to the browser vendor. Mixed speech and spoken number words are unreliable.

## Run in GitHub Codespaces

Use Python 3.11+ and Node 22.12+ or 24. Run from the repository root and keep the forwarded port private.

```sh
cd frontend
npm install
npm run build
cd ../backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m alembic upgrade head
python -m uvicorn app.main:app --host 0.0.0.0 --port 3000
```

Open forwarded port 3000. API docs live at /docs. SQLite persists in backend/courierflow.db. For PostgreSQL set DATABASE_URL in the environment before migration and startup using a postgresql+psycopg URL. PostgreSQL has not yet been integration tested.

## Design

One daily log per employee and date owns multiple expense rows. Categories are independent records. The API writes a whole day in one transaction, stores money in integer paise and derives pending covers on save. Reports filter by employee, year and month.

## Next

Add authenticated access, corrections with an audit trail, full branch expense categories and field tests with Tamil speakers. Saved days currently reject duplicate submissions. Use fictional data only.
