"""FastAPI + SQLite API integration tests using httpx ASGITransport."""

from __future__ import annotations

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
import pytest
from sqlalchemy.orm import sessionmaker

from app.database import Base, create_db_engine, get_db
from app.main import app
from app.services.data_loader import seed_database_from_csv


class SyncASGIClient:
    """Synchronous test wrapper over httpx.AsyncClient + ASGITransport."""

    def __init__(self, asgi_app):
        self.transport = httpx.ASGITransport(app=asgi_app)

    def request(self, method: str, url: str, **kwargs) -> httpx.Response:
        async def _call():
            async with httpx.AsyncClient(
                transport=self.transport, base_url="http://testserver"
            ) as ac:
                return await ac.request(method, url, **kwargs)

        return asyncio.run(_call())

    def get(self, url: str, **kwargs) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def put(self, url: str, **kwargs) -> httpx.Response:
        return self.request("PUT", url, **kwargs)


@pytest.fixture()
def client():
    with TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_railway.db"
        test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
        TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
        Base.metadata.create_all(bind=test_engine)

        db = TestingSession()
        seed_database_from_csv(db)
        db.close()

        async def override_get_db():
            session = TestingSession()
            try:
                yield session
            finally:
                session.close()

        app.dependency_overrides[get_db] = override_get_db
        yield SyncASGIClient(app)
        app.dependency_overrides.clear()
        test_engine.dispose()


def test_health_and_reference_endpoints(client: SyncASGIClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["database_connected"] is True

    stations = client.get("/api/stations").json()
    assert len(stations) == 1
    assert stations[0]["station_code"] == "YNK"

    tracks = client.get("/api/tracks").json()
    assert {t["track_id"] for t in tracks} == {"TRK_A", "TRK_B"}

    trains = client.get("/api/trains").json()
    assert len(trains) >= 15

    schedules = client.get("/api/schedules?service_date=2026-12-17").json()
    assert len(schedules) == 17


def test_create_request_generate_top_three_and_select_window(client: SyncASGIClient):
    create_res = client.post(
        "/api/maintenance-requests",
        json={
            "station_id": "STN_YNK",
            "track_id": "TRK_A",
            "maintenance_date": "2026-12-17",
            "maintenance_type": "TRACK_TAMPING",
            "duration_minutes": 120,
            "clearance_before_minutes": 15,
            "clearance_after_minutes": 15,
            "allow_diversion": False,
            "notes": "API integration test request",
        },
    )
    assert create_res.status_code == 201
    req = create_res.json()
    req_id = req["request_id"]
    assert req["status"] == "PENDING"

    gen_res = client.post(f"/api/recommendations/{req_id}/generate")
    assert gen_res.status_code == 200
    bundle = gen_res.json()
    assert bundle["has_feasible_window"] is True
    assert len(bundle["recommendations"]) == 3
    scores = [r["disruption_score"] for r in bundle["recommendations"]]
    assert scores == sorted(scores)
    assert len(bundle["data_provenance_warnings"]) >= 1

    # Select best window
    best = bundle["recommendations"][0]
    sel_res = client.post(
        f"/api/maintenance-requests/{req_id}/select-window",
        json={
            "window_start": best["window_start"],
            "window_end": best["window_end"],
        },
    )
    assert sel_res.status_code == 200
    assert sel_res.json()["status"] == "APPROVED"

    fetched = client.get(f"/api/recommendations/{req_id}").json()
    assert fetched["request"]["selected_window_start"] == best["window_start"]


def test_infeasible_day_returns_zero_recommendations(client: SyncASGIClient):
    create_res = client.post(
        "/api/maintenance-requests",
        json={
            "station_id": "STN_YNK",
            "track_id": "TRK_A",
            "maintenance_date": "2026-12-18",
            "maintenance_type": "OHE_INSPECTION",
            "duration_minutes": 120,
            "clearance_before_minutes": 15,
            "clearance_after_minutes": 15,
        },
    )
    assert create_res.status_code == 201
    req_id = create_res.json()["request_id"]

    gen_res = client.post(f"/api/recommendations/{req_id}/generate")
    assert gen_res.status_code == 200
    bundle = gen_res.json()
    assert bundle["has_feasible_window"] is False
    assert bundle["recommendations"] == []
    assert len(bundle["rejected_windows"]) > 0


def test_validation_rejects_invalid_inputs_and_settings_persist(client: SyncASGIClient):
    bad_req = client.post(
        "/api/maintenance-requests",
        json={
            "station_id": "STN_UNKNOWN",
            "track_id": "TRK_A",
            "maintenance_date": "2026-12-17",
            "maintenance_type": "RAIL_GRINDING",
            "duration_minutes": 60,
        },
    )
    assert bad_req.status_code == 404

    settings = client.get("/api/settings").json()
    settings["assumptions"]["clearance_buffers"]["default_before_minutes"] = 20
    put_res = client.put("/api/settings", json={"assumptions": settings["assumptions"]})
    assert put_res.status_code == 200
    assert put_res.json()["assumptions"]["clearance_buffers"]["default_before_minutes"] == 20
