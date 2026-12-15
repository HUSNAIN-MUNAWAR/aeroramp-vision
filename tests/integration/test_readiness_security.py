from __future__ import annotations

from aeroramp import main


def test_readiness_does_not_expose_database_exception(monkeypatch) -> None:
    def fail_connect():
        raise RuntimeError("postgres://user:secret@example.invalid/aeroramp")

    monkeypatch.setattr(main.engine, "connect", fail_connect)

    response = main.readiness()

    assert response.status_code == 503
    assert response.body is not None
    assert b"user:secret" not in response.body
    assert b"Database readiness check failed" in response.body
