# NetPulse network monitoring API

A small layered FastAPI application for registering network devices and recording an alert when a device changes from online to offline. This is an architecture exercise only: it does not contact devices and does not use a database. Device and alert data are held in memory and reset when the server restarts.

## Setup

From this project directory, create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

## Run

```bash
python -m uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) for Swagger UI or [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json) for the generated API contract. Stop the server with Ctrl+C.

## Test

From the project directory, with the virtual environment active:

```bash
python -m pytest -q
```

Each service test creates a fresh in-memory repository, so it does not need a running server.

## Try the offline alert in Swagger

1. Restart the server for a clean in-memory state.
2. In `POST /devices`, register:

   ```json
   {
     "device_id": "RTR-101",
     "name": "Branch Router",
     "device_type": "router",
     "ip_address": "192.168.10.1",
     "status": "online"
   }
   ```

   Expect `201 Created`.
3. In `PATCH /devices/{device_id}/status`, set `device_id` to `RTR-101` and submit:

   ```json
   { "status": "offline" }
   ```

   Expect `200 OK` and an offline device response.
4. Repeat that PATCH once. It remains `200 OK`, but does not create another alert.
5. Run `GET /alerts`. It should contain exactly one alert for `RTR-101`.
6. Submit the same registration again to confirm the API responds with `409 Conflict`.

`GET /health` should return `{"status":"ok"}`. Invalid device input (for example, a non-IPv4 address or an unsupported device type) returns `422 Unprocessable Entity`; a missing device returns `404 Not Found`.

## Architecture

- **Routes** (`app/routes/devices.py`) define the HTTP endpoints and translate service errors into HTTP status codes.
- **Service** (`app/services/device_service.py`) applies registration, not-found, and online-to-offline transition rules without depending on FastAPI.
- **Repository** (`app/repositories/device_repository.py`) owns the in-memory dictionaries and lists and returns copies of stored models.
- **Events** (`app/events.py`) creates the timestamped offline alert and stores it through the repository interface.
- **Models** (`app/models.py`) validate request/response data, including IPv4 addresses and allowed device/status values.

The application is a modular monolith: the layers are separate modules, but the API is run and deployed as one application. FastAPI builds `/openapi.json` from registered routes, their response metadata, and the Pydantic request/response models; Swagger UI at `/docs` renders that contract. A later database repository can implement the same repository operations and be supplied to `DeviceService`, leaving its business rules independent of the storage choice.
