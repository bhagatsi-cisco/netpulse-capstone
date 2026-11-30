from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.db.database import Base, engine
from app.db import models as db_models  # Registers ORM tables in Base.metadata.
from app.routes.devices import create_devices_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="NetPulse Network Monitoring API", lifespan=lifespan)
app.include_router(create_devices_router())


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
