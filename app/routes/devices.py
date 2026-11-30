from typing import List

from fastapi import APIRouter, HTTPException, status

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate
from app.repositories.device_repository import DeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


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
        try:
            return service.register(device)
        except DeviceAlreadyExistsError as error:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Device {error} already exists.",
            ) from error

    @router.get("/devices", response_model=List[DeviceResponse])
    def list_devices() -> List[DeviceResponse]:
        return service.list()

    @router.get(
        "/devices/{device_id}",
        response_model=DeviceResponse,
        responses={
            status.HTTP_404_NOT_FOUND: {"description": "Device not found."}
        },
    )
    def get_device(device_id: str) -> DeviceResponse:
        try:
            return service.get(device_id)
        except DeviceNotFoundError as error:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Device {error} not found.",
            ) from error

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
        try:
            return service.update_status(device_id, update.status)
        except DeviceNotFoundError as error:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Device {error} not found.",
            ) from error

    @router.get("/alerts", response_model=List[AlertResponse])
    def list_alerts() -> List[AlertResponse]:
        return service.list_alerts()

    return router


def build_devices_router(repository: DeviceRepository) -> APIRouter:
    return create_devices_router(DeviceService(repository))
