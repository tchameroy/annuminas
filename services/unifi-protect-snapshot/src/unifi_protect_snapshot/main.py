import asyncio
import json
import os
import time
from pathlib import Path

import httpx
import yaml
from fastapi import FastAPI, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, generate_latest

app = FastAPI(title="unifi-protect-snapshot")

DATA_DIR = Path(os.getenv("DATA_DIR", "/data"))
CONFIG_PATH = Path(os.getenv("CONFIG_PATH", "/config/cameras.yaml"))

UNIFI_HOST = os.getenv("UNIFI_HOST")
UNIFI_USERNAME = os.getenv("UNIFI_USERNAME")
UNIFI_PASSWORD = os.getenv("UNIFI_PASSWORD")

VERIFY_SSL = os.getenv("VERIFY_SSL", "false").lower() == "true"
DEFAULT_REFRESH_SECONDS = int(os.getenv("REFRESH_SECONDS", "60"))

snapshot_success = Gauge(
    "unifi_protect_snapshot_success",
    "Whether the last snapshot attempt succeeded",
    ["camera"],
)

snapshot_last_success = Gauge(
    "unifi_protect_snapshot_last_success_timestamp",
    "Unix timestamp of the last successful snapshot",
    ["camera"],
)

snapshot_failures = Counter(
    "unifi_protect_snapshot_failures_total",
    "Total snapshot failures",
    ["camera"],
)

snapshot_size = Gauge(
    "unifi_protect_snapshot_image_size_bytes",
    "Size of the latest snapshot image",
    ["camera"],
)


def load_cameras() -> list[dict]:
    if not CONFIG_PATH.exists():
        raise RuntimeError(f"Camera config not found: {CONFIG_PATH}")

    config = yaml.safe_load(CONFIG_PATH.read_text()) or {}
    cameras = config.get("cameras", [])

    enabled_cameras = [
        camera for camera in cameras
        if camera.get("enabled", True)
    ]

    if not enabled_cameras:
        raise RuntimeError("No enabled cameras found in config")

    return enabled_cameras


async def login(client: httpx.AsyncClient) -> None:
    response = await client.post(
        f"https://{UNIFI_HOST}/api/auth/login",
        json={
            "username": UNIFI_USERNAME,
            "password": UNIFI_PASSWORD,
        },
    )
    response.raise_for_status()


async def fetch_snapshot(
    client: httpx.AsyncClient,
    camera_name: str,
    camera_display_name: str,
    camera_id: str,
) -> None:
    camera_dir = DATA_DIR / camera_name
    camera_dir.mkdir(parents=True, exist_ok=True)

    snapshot_path = camera_dir / "latest.jpg"
    metadata_path = camera_dir / "metadata.json"

    try:
        snapshot_url = f"https://{UNIFI_HOST}/proxy/protect/integration/v1/cameras/{camera_id}/snapshot"

        response = await client.get(snapshot_url)

        if response.status_code == 401:
            print(f"Session expired while fetching camera={camera_name}; logging in again", flush=True)
            await login(client)
            response = await client.get(snapshot_url)

        response.raise_for_status()

        image = response.content
        captured = int(time.time())

        snapshot_path.write_bytes(image)

        metadata = {
            "name": camera_name,
            "display_name": camera_display_name,
            "id": camera_id,
            "captured": captured,
            "size": len(image),
            "success": True,
        }

        metadata_path.write_text(json.dumps(metadata, indent=2))

        snapshot_success.labels(camera=camera_name).set(1)
        snapshot_last_success.labels(camera=camera_name).set(captured)
        snapshot_size.labels(camera=camera_name).set(len(image))

    except Exception as error:
        print(f"Snapshot fetch failed for camera={camera_name}: {error}", flush=True)

        snapshot_success.labels(camera=camera_name).set(0)
        snapshot_failures.labels(camera=camera_name).inc()


async def snapshot_loop() -> None:
    cameras = load_cameras()

    async with httpx.AsyncClient(verify=VERIFY_SSL, timeout=30.0) as client:
        await login(client)

        while True:
            for camera in cameras:
                await fetch_snapshot(
                    client=client,
                    camera_name=camera["name"],
                    camera_display_name=camera.get("display_name", camera["name"]),
                    camera_id=camera["id"],
                )

            await asyncio.sleep(DEFAULT_REFRESH_SECONDS)


@app.on_event("startup")
async def startup() -> None:
    if not UNIFI_HOST or not UNIFI_USERNAME or not UNIFI_PASSWORD:
        raise RuntimeError("UNIFI_HOST, UNIFI_USERNAME, and UNIFI_PASSWORD are required")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    asyncio.create_task(snapshot_loop())


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


@app.get("/cameras")
def cameras() -> list[dict]:
    return load_cameras()


@app.get("/cameras/{camera_name}/latest.jpg")
def latest_snapshot(camera_name: str) -> Response:
    path = DATA_DIR / camera_name / "latest.jpg"

    if not path.exists():
        raise HTTPException(status_code=404, detail="Snapshot not found")

    return Response(
        content=path.read_bytes(),
        media_type="image/jpeg",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )


@app.get("/cameras/{camera_name}/metadata.json")
def metadata(camera_name: str) -> dict:
    path = DATA_DIR / camera_name / "metadata.json"

    if not path.exists():
        raise HTTPException(status_code=404, detail="Metadata not found")

    return json.loads(path.read_text())


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)