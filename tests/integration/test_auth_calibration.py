from aeroramp.db.models import OrganizationMembership, User
from aeroramp.db.session import SessionLocal
from fastapi.testclient import TestClient
from sqlalchemy import select


def test_login_and_metric_rule_requires_calibration(
    client: TestClient, admin_headers: dict[str, str], seeded: dict[str, str]
) -> None:
    me = client.get("/api/v1/auth/me", headers=admin_headers)
    assert me.status_code == 200
    response = client.post(
        "/api/v1/safety-rules",
        headers=admin_headers,
        json={
            "camera_id": seeded["camera_id"],
            "name": "Speed candidate",
            "rule_type": "excess_speed",
            "severity": "high",
            "config": {"classes": ["service_vehicle"], "threshold_mps": 5},
            "cooldown_seconds": 5,
            "debounce_seconds": 1,
        },
    )
    assert response.status_code == 409
    detail = response.json()["detail"]
    assert detail["code"] == "CAMERA_CALIBRATION_REQUIRED"


def test_refresh_rechecks_current_membership(client: TestClient, seeded: dict[str, str]) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@aeroramp.local", "password": "AeroRamp-Dev-2026!"},
    )
    assert login.status_code == 200
    refresh_token = login.json()["refresh_token"]

    with SessionLocal() as db:
        membership = db.scalar(
            select(OrganizationMembership)
            .join(User)
            .where(
                User.email == "admin@aeroramp.local",
                OrganizationMembership.organization_id == seeded["organization_id"],
            )
        )
        assert membership is not None
        db.delete(membership)
        db.commit()

    response = client.post("/api/v1/auth/refresh", data={"refresh_token": refresh_token})
    assert response.status_code == 401
