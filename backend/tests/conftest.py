from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    db_path = tmp_path / "twiggy.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.delenv("DATABASE_URL_UNPOOLED", raising=False)
    monkeypatch.setenv(
        "TWIGGY_DATA_DIR",
        str(Path(__file__).resolve().parents[2] / "data" / "twiggy_genie_v1"),
    )
    from twiggy.agent import reset_sessions
    from twiggy.db import reset_engine
    from twiggy.main import create_app

    reset_sessions()
    reset_engine()
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
    reset_sessions()
    reset_engine()
