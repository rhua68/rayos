from datetime import timedelta

from fastapi.testclient import TestClient

from app import clock
from app.db import SessionLocal
from app.main import app
from app.models import Office
from app.seed import build


def test_demo_data_from_an_earlier_day_is_rebuilt_on_the_next_request():
    build()
    with SessionLocal() as s:
        s.query(Office).filter_by(is_demo=True).one().seeded_on = clock.today() - timedelta(days=1)
        s.commit()
    with TestClient(app) as c:
        names = [m["patient"]["name"] for m in c.get("/api/huddle").json()["matches"]]
    assert "Maria Lopez" in names
    with SessionLocal() as s:
        assert s.query(Office).filter_by(is_demo=True).one().seeded_on == clock.today()
