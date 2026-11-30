from typing import List

from fastapi import APIRouter, status

from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceSummary,
    ProbeResponse,
    StatusUpdate,
)
from app.repositories.contracts import DeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import ProbeResult, simulate_device_probe


def create_devices_router(service: DeviceService) -> APIRouter:
    router = APIRouter()

    @router.post(
        "/devices",
        response_model=DeviceResponse,
        status_code=status.HTTP_201_CREATED,
        responses={
            status.HTTP_409_CONFLICT: {
                "description": "A device with this device_id already exists."
            }
        },
    )
    def register_device(device: DeviceCreate) -> DeviceResponse:
        return service.register(device)

    @router.get("/devices", response_model=List[DeviceResponse])
    def list_devices() -> List[DeviceResponse]:
        return service.list()

    @router.get("/devices/summary", response_model=DeviceSummary)
    def get_device_summary() -> DeviceSummary:
        return service.get_device_summary()

    @router.get(
        "/devices/{device_id}",
        response_model=DeviceResponse,
        responses={
            status.HTTP_404_NOT_FOUND: {"description": "Device not found."}
        },
    )
    def get_device(device_id: str) -> DeviceResponse:
        return service.get(device_id)

    @router.get(
        "/devices/{device_id}/probe",
        response_model=ProbeResponse,
        responses={
            status.HTTP_404_NOT_FOUND: {"description": "Device not found."}
        },
    )
    async def probe_device(device_id: str) -> ProbeResult:
        service.get(device_id)
        return await simulate_device_probe(device_id)

    @router.patch(
        "/devices/{device_id}/status",
        response_model=DeviceResponse,
        responses={
            status.HTTP_404_NOT_FOUND: {"description": "Device not found."}
        },
    )
    def update_device_status(
        device_id: str, update: StatusUpdate
    ) -> DeviceResponse:
        return service.update_status(device_id, update.status)

    @router.get("/alerts", response_model=List[AlertResponse])
    def list_alerts() -> List[AlertResponse]:
        return service.list_alerts()

    return router


def build_devices_router(repository: DeviceRepository) -> APIRouter:
    return create_devices_router(DeviceService(repository))
