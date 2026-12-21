from io import BytesIO
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from openpyxl import load_workbook


def test_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    command.upgrade(Config("alembic.ini"), "head")
    from app.main import app
    client = TestClient(app)
    assert client.get("/api/options").json()["employees"]
    data = dict(employee_id=1, day="2026-11-30", taken=50, delivered=45,
                distance_km="65.20", items=[dict(category_id=1, paise=20010),
                                           dict(category_id=2, paise=10020)])

    def post(**changes):
        return client.post("/api/logs", json=data | changes)

    assert post(delivered=51).status_code == 422
    assert post(items=[dict(category_id=999, paise=100)]).status_code == 409
    assert post().json() == {"pending": 5, "paise": 30030}
    assert post().status_code == 409
    for changes in [dict(day="2026-12-01"), dict(day="2026-11-01"), dict(employee_id=2)]:
        assert post(**changes).status_code == 201
    url = "/api/report?employee_id=1&day=2026-11-30"
    result = client.get(url).json()
    assert (result["today"], result["month"]) == (30030, 60060)
    book = load_workbook(BytesIO(client.get(url + "&excel=true").content))
    assert book.active["D6"].value == 600.60
