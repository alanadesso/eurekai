import os
import tempfile

# Must be set before any eurekai import — config/engine are module-level singletons.
_db_fd, _db_path = tempfile.mkstemp(prefix="eurekai-test-", suffix=".db")
os.environ["DATABASE_URL"] = f"sqlite:///{_db_path}"
os.environ["EUREKAI_MOCK_AGENTS"] = "1"
os.environ["EUREKAI_MOCK_FAIL"] = ""

import pytest
from fastapi.testclient import TestClient

from eurekai.db import Base, SessionLocal, engine
from eurekai.main import app


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def db_session():
    with SessionLocal() as session:
        yield session
