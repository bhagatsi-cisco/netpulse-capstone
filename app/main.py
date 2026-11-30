from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.devices import build_devices_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError


repository = InMemoryDeviceRepository()
app = FastAPI(title="NetPulse Network Monitoring API")
app.include_router(build_devices_router(repository))


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(
    request: Request, error: DeviceAlreadyExistsError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": f"Device {error} already exists."},
    )


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(
    request: Request, error: DeviceNotFoundError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": f"Device {error} not found."},
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
