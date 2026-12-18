import os
import tempfile

# Point the app at a throwaway database before anything imports app.db.
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name}"
os.environ.pop("READYCHAIR_REAL_CLOCK", None)

import pytest  # noqa: E402

from app.clock import now  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.engine.context import Ctx  # noqa: E402
from app.models import Office  # noqa: E402
from app.pms.mock import MockPMS  # noqa: E402
from app.seed import build  # noqa: E402


@pytest.fixture()
def ctx():
    build()
    s = SessionLocal()
    office_id = s.query(Office).filter_by(is_demo=True).one().id
    yield Ctx(s, MockPMS(s, office_id), now())
    s.close()
