import asyncio
import json
import os
import time
import logging
import ssl
from urllib.parse import urlsplit

import websockets
from pathlib import Path

import httpx
import yaml
from fastapi import FastAPI, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, generate_latest

app = FastAPI(title="unifi-protect-snapshot")
logger = logging.getLogger("unifi_protect_snapshot")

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


async def livestream_snapshot(client: httpx.AsyncClient, camera_id: str, channel: int = 1) -> bytes:
    """Extract one frame from Protect's authenticated fMP4 livestream."""
    response = await client.get(
        f"https://{UNIFI_HOST}/proxy/protect/api/ws/livestream",
        params={"camera": camera_id, "channel": str(channel), "lens": "0", "type": "fmp4",
                "chunkSize": "16384", "fragmentDurationMillis": "1000", "progressive": "",
                "allowPartialGOP": "", "rebaseTimestampsToZero": "true",
                "useWallClock": "false", "requestId": "snapshot-service"},
    )
    if response.status_code == 401:
        await login(client)
        response = await client.get(response.request.url)
    response.raise_for_status()
    minted = urlsplit(response.json()["url"])
    if minted.scheme != "wss" or not minted.path.startswith("/ws/livestream"):
        raise ValueError("Invalid Protect livestream URL")
    url = f"wss://{UNIFI_HOST}/proxy/protect{minted.path}?{minted.query}"
    context = ssl.create_default_context()
    if not VERIFY_SSL:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    headers = {"Cookie": "; ".join(f"{k}={v}" for k, v in client.cookies.items())}
    buffer = bytearray()
    init = None
    parts = {}
    segments = 0
    media = bytearray()
    async with asyncio.timeout(20):
        async with websockets.connect(url, ssl=context, additional_headers=headers,
                                      open_timeout=8, max_size=8 * 1024 * 1024) as socket:
            while segments < 2:
                message = await socket.recv()
                if not isinstance(message, bytes):
                    continue
                buffer.extend(message)
                while len(buffer) >= 4:
                    kind = buffer[0]
                    length = int.from_bytes(buffer[1:4], "big")
                    if kind not in range(247, 256) or length > 8 * 1024 * 1024:
                        raise ValueError("Invalid Protect livestream frame")
                    if len(buffer) < length + 4:
                        break
                    data = bytes(buffer[4:4 + length])
                    del buffer[:4 + length]
                    if kind == 250:
                        init = data
                    elif kind == 249:
                        parts = {}
                    elif kind in (251, 252, 253, 254):
                        parts.setdefault(kind, []).append(data)
                    elif kind == 255:
                        if init is None:
                            continue
                        for part in (251, 254, 252, 253):
                            for chunk in parts.get(part, []):
                                media.extend(chunk)
                        segments += 1
                        if len(media) > 16 * 1024 * 1024:
                            raise ValueError("Protect livestream exceeded size limit")
    process = await asyncio.create_subprocess_exec(
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-i", "pipe:0",
        "-frames:v", "1", "-f", "image2pipe", "-vcodec", "mjpeg", "pipe:1",
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        async with asyncio.timeout(15):
            image, _ = await process.communicate(init + media)
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()
    if process.returncode != 0 or not image.startswith(b"\xff\xd8") or not image.endswith(b"\xff\xd9"):
        raise ValueError("Unable to decode livestream JPEG")
    return image


def atomic_write(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_bytes(data)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


async def fetch_snapshot(client: httpx.AsyncClient, camera_name: str,
                         camera_display_name: str, camera_id: str) -> None:
    camera_dir = DATA_DIR / camera_name
    try:
        camera_dir.mkdir(parents=True, exist_ok=True)
        snapshot_url = f"https://{UNIFI_HOST}/proxy/protect/integration/v1/cameras/{camera_id}/snapshot"
        try:
            response = await client.get(snapshot_url)
            if response.status_code == 401:
                await login(client)
                response = await client.get(snapshot_url)
            response.raise_for_status()
            image = response.content
            if not image.startswith(b"\xff\xd8") or not image.endswith(b"\xff\xd9"):
                raise ValueError("Protect returned an invalid JPEG")
        except (httpx.HTTPError, ValueError) as error:
            logger.warning("Native snapshot failed camera=%s error=%s; trying livestream",
                           camera_name, type(error).__name__)
            for attempt in range(2):
                try:
                    image = await livestream_snapshot(client, camera_id, channel=1 if attempt == 0 else 2)
                    break
                except Exception as fallback_error:
                    if attempt == 1:
                        raise
                    logger.warning("Livestream retry camera=%s error=%s",
                                   camera_name, type(fallback_error).__name__)
                    await asyncio.sleep(1)
        captured = int(time.time())
        metadata = {"name": camera_name, "display_name": camera_display_name, "id": camera_id,
                    "captured": captured, "size": len(image), "success": True}
        atomic_write(camera_dir / "latest.jpg", image)
        atomic_write(camera_dir / "metadata.json", json.dumps(metadata, indent=2).encode())
        snapshot_success.labels(camera=camera_name).set(1)
        snapshot_last_success.labels(camera=camera_name).set(captured)
        snapshot_size.labels(camera=camera_name).set(len(image))
    except Exception as error:
        logger.error("Snapshot fetch failed camera=%s error=%s", camera_name, type(error).__name__)
        snapshot_success.labels(camera=camera_name).set(0)
        snapshot_failures.labels(camera=camera_name).inc()


async def camera_loop(camera: dict) -> None:
    name = camera["name"]
    async with httpx.AsyncClient(verify=VERIFY_SSL, timeout=8.0) as client:
        authenticated = False
        while True:
            try:
                if not authenticated:
                    await login(client)
                    authenticated = True
                await fetch_snapshot(client, name, camera.get("display_name", name), camera["id"])
            except Exception as error:
                authenticated = False
                logger.error("Camera loop failed camera=%s error=%s", name, type(error).__name__)
                snapshot_success.labels(camera=name).set(0)
                snapshot_failures.labels(camera=name).inc()
            await asyncio.sleep(DEFAULT_REFRESH_SECONDS)


async def snapshot_loop() -> None:
    cameras = load_cameras()
    await asyncio.gather(*(camera_loop(camera) for camera in cameras))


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