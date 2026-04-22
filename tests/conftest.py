import os
import sqlite3
import pytest
from starlette.testclient import TestClient

# Fixed user IDs for deterministic tests
USER_1 = "00000000-0000-0000-0000-000000000001"
USER_2 = "00000000-0000-0000-0000-000000000002"


def _patch_db(monkeypatch, db_path: str) -> None:
    """Patch the already-imported DATABASE_URL bindings to use tmp db."""
    monkeypatch.setenv("DATABASE_URL", db_path)
    import app.config as _config
    import app.database as _database
    monkeypatch.setattr(_config, "DATABASE_URL", db_path, raising=False)
    monkeypatch.setattr(_database, "DATABASE_URL", db_path, raising=False)


def _make_client(db_path: str) -> TestClient:
    """Return a TestClient over the app using the given DB path.

    The lifespan calls init_db() and seed_if_empty(). Because DATABASE_URL has
    already been patched in the module bindings and in os.environ, both calls
    will operate on the tmp DB.
    """
    from app.main import app
    from app.database import init_db
    init_db(db_path)
    return TestClient(app)


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Bare client — empty DB, no users."""
    db_path = str(tmp_path / "test.db")
    _patch_db(monkeypatch, db_path)
    with _make_client(db_path) as c:
        yield c


@pytest.fixture
def seeded_db(tmp_path, monkeypatch):
    """DB with USER_1 pre-inserted. Returns (db_path, conn)."""
    db_path = str(tmp_path / "seeded.db")
    _patch_db(monkeypatch, db_path)
    from app.database import init_db
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(
        "INSERT INTO users (id, username) VALUES (?, ?)",
        (USER_1, "user_one"),
    )
    conn.commit()
    yield db_path, conn
    conn.close()


@pytest.fixture
def seeded_client(seeded_db):
    """TestClient with USER_1 available. Returns (client, user_id)."""
    db_path, _conn = seeded_db
    from app.main import app
    with TestClient(app) as c:
        yield c, USER_1


@pytest.fixture
def two_user_db(tmp_path, monkeypatch):
    """DB with USER_1 and USER_2. Returns (db_path, conn)."""
    db_path = str(tmp_path / "two_users.db")
    _patch_db(monkeypatch, db_path)
    from app.database import init_db
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(
        "INSERT INTO users (id, username) VALUES (?, ?)", (USER_1, "user_one")
    )
    conn.execute(
        "INSERT INTO users (id, username) VALUES (?, ?)", (USER_2, "user_two")
    )
    conn.commit()
    yield db_path, conn
    conn.close()


@pytest.fixture
def two_user_client(two_user_db):
    """TestClient with USER_1 and USER_2. Returns (client, user1_id, user2_id)."""
    _db_path, _conn = two_user_db
    from app.main import app
    with TestClient(app) as c:
        yield c, USER_1, USER_2


@pytest.fixture
def db_conn(tmp_path, monkeypatch):
    """Raw SQLite connection with two users — for Test 4 (ranking discrimination)."""
    db_path = str(tmp_path / "ranking.db")
    _patch_db(monkeypatch, db_path)
    from app.database import init_db
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(
        "INSERT INTO users (id, username) VALUES (?, ?)", (USER_1, "user_one")
    )
    conn.execute(
        "INSERT INTO users (id, username) VALUES (?, ?)", (USER_2, "user_two")
    )
    conn.commit()
    yield conn
    conn.close()
