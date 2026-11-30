# NetPulse network monitoring API

A small layered FastAPI application for registering network devices and recording an alert when a device changes from online to offline. This is an architecture exercise only: it does not contact devices and does not use a database. Device and alert data are held in memory and reset when the server restarts.

## Setup

Hands-on 2 requires Python 3.11 or newer. From this project directory, create
and activate a virtual environment (replace `python3.12` with your installed
Python 3.11+ command if needed):

```bash
python3.12 -m venv .venv-hands-on2
source .venv-hands-on2/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate with `.venv-hands-on2\Scripts\Activate.ps1`.
If this environment already exists and dependencies are installed, just
activate it; there is no need to create it or install packages again.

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

Run the independent I/O demonstration from the project directory:

```bash
python -m examples.async_probe_demo
```

It prints three simulated results for both sequential and concurrent waits.
The concurrent run normally takes about 0.2 seconds versus 0.6 seconds for
the sequential run; actual timings vary.

## Try the full workflow in Swagger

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
3. Register a second device using `POST /devices`:

   ```json
   {
     "device_id": "SW-102",
     "name": "Floor Switch",
     "device_type": "switch",
     "ip_address": "192.168.10.2",
     "status": "online"
   }
   ```

4. Run `GET /devices/summary`. Expect two total, two online, zero offline,
   and `["router", "switch"]` as the sorted unique device types.
5. In `PATCH /devices/{device_id}/status`, set `device_id` to `RTR-101` and submit:

   ```json
   { "status": "offline" }
   ```

   Expect `200 OK` and an offline device response.
6. Run `GET /devices/summary` again: expect one online and one offline.
7. Repeat the PATCH once. It remains `200 OK`, but does not create another alert.
8. Run `GET /alerts`. It should contain exactly one alert for `RTR-101`.
9. Run `GET /devices/{device_id}/probe` for `RTR-101`. The simulated result
   reports `reachable: true` and `simulated: true`; it does not change the
   device's offline status or create alerts.
10. Submit the `RTR-101` registration again to confirm `409 Conflict`. Try
    `GET /devices/{device_id}` or the probe with an unknown ID for `404`,
    and an invalid status such as `"unknown"` in a PATCH for `422`.

All data resets on server restart. Restart Uvicorn, then run `GET /devices`
and `GET /alerts`: both should return empty lists.

`GET /health` should return `{"status":"ok"}`. Invalid device input (for example, a non-IPv4 address or an unsupported device type) returns `422 Unprocessable Entity`; a missing device returns `404 Not Found`.

## Architecture

- **Routes** (`app/routes/devices.py`) define the HTTP endpoints; centralized handlers in `app/main.py` translate service errors into HTTP status codes.
- **Service** (`app/services/device_service.py`) applies registration, not-found, and online-to-offline transition rules without depending on FastAPI.
- **Repository** (`app/repositories/device_repository.py`) owns the in-memory dictionaries and lists and returns copies of stored models. The `DeviceRepository` protocol in `app/repositories/contracts.py` describes its operations.
- **Events** (`app/events.py`) creates the timestamped offline alert and stores it through the repository interface.
- **Models** (`app/models.py`) validate request/response data, including IPv4 addresses and allowed device/status values.
- **Probe** (`app/services/probe.py`) demonstrates asynchronous waiting; it never contacts a network device.

The application is a modular monolith: the layers are separate modules, but the API is run and deployed as one application. FastAPI builds `/openapi.json` from registered routes, their response metadata, and the Pydantic request/response models; Swagger UI at `/docs` renders that contract. A later database repository can implement the same repository operations and be supplied to `DeviceService`, leaving its business rules independent of the storage choice.
