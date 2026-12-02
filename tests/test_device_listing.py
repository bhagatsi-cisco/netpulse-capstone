from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import Base, get_session
from app.main import api, app


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    test_engine = create_engine(
        f"sqlite:///{tmp_path / 'device-listing.db'}",
        connect_args={"check_same_thread": False},
    )
    test_session_factory = sessionmaker(bind=test_engine)

    def override_get_session() -> Iterator[Session]:
        session = test_session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    api.state.database_engine = test_engine
    api.dependency_overrides[get_session] = override_get_session
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        api.dependency_overrides.clear()
        del api.state.database_engine
        test_engine.dispose()


def _register(
    client: TestClient,
    device_id: str,
    name: str,
    device_type: str = "router",
    status: str = "online",
) -> None:
    response = client.post(
        "/devices",
        json={
            "device_id": device_id,
            "name": name,
            "device_type": device_type,
            "ip_address": "192.168.10.1",
            "status": status,
        },
    )
    assert response.status_code == 201


def test_device_list_filters_and_paginates_in_sorted_order(
    client: TestClient,
) -> None:
    _register(client, "RTR-Z", "Cisco Router", status="online")
    _register(client, "RTR-B", "Branch Router", status="offline")
    _register(client, "SW-A", "Cisco Switch", "switch")
    _register(client, "SRV-M", "Monitoring Server", "server", "offline")

    assert [item["device_id"] for item in client.get("/devices").json()] == [
        "RTR-B",
        "RTR-Z",
        "SRV-M",
        "SW-A",
    ]
    assert [
        item["device_id"] for item in client.get("/devices?status=offline").json()
    ] == ["RTR-B", "SRV-M"]
    assert [
        item["device_id"]
        for item in client.get("/devices?device_type=router").json()
    ] == ["RTR-B", "RTR-Z"]
    assert [
        item["device_id"] for item in client.get("/devices?search=cIsCo").json()
    ] == ["RTR-Z", "SW-A"]
    assert [
        item["device_id"]
        for item in client.get("/devices?limit=2&offset=1").json()
    ] == ["RTR-Z", "SRV-M"]


def test_offset_without_limit_uses_default_page_size(client: TestClient) -> None:
    for index in range(23):
        _register(client, f"DEV-{index:02d}", f"Device {index:02d}")

    all_devices = client.get("/devices").json()
    page = client.get("/devices?offset=2").json()
    assert len(all_devices) == 23
    assert len(page) == 20
    assert page[0]["device_id"] == "DEV-02"
    assert page[-1]["device_id"] == "DEV-21"
    assert len(client.get("/devices?limit=5").json()) == 5


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1"])
def test_invalid_pagination_returns_422(client: TestClient, query: str) -> None:
    response = client.get(f"/devices?{query}")

    assert response.status_code == 422