from fastapi import FastAPI

from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.devices import build_devices_router


repository = InMemoryDeviceRepository()
app = FastAPI(title="NetPulse Network Monitoring API")
app.include_router(build_devices_router(repository))


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
