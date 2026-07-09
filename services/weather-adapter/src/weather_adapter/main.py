import logging
import os
from datetime import datetime, timedelta, timezone
from html import escape
from typing import Any
from zoneinfo import ZoneInfo

import httpx
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import HTMLResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="weather-adapter")

NWS_FORECAST_URL = os.getenv("NWS_FORECAST_URL")
CACHE_TTL_MINUTES = int(os.getenv("CACHE_TTL_MINUTES", "15"))
DISPLAY_TIMEZONE = ZoneInfo("America/Denver")

if not NWS_FORECAST_URL:
    raise RuntimeError("NWS_FORECAST_URL environment variable is required")

logger.info(
    "Weather adapter configured with cache TTL of %s minutes",
    CACHE_TTL_MINUTES,
)

_cache: dict[str, Any] = {
    "raw": None,
    "daily": None,
    "fetched_at": None,
}

NWS_REFRESH_TOTAL = Counter(
    "weather_adapter_nws_refresh_total",
    "Total NWS refresh attempts",
    ["result"],
)

NWS_REFRESH_DURATION_SECONDS = Histogram(
    "weather_adapter_nws_refresh_duration_seconds",
    "NWS refresh duration in seconds",
)

CACHE_HITS_TOTAL = Counter(
    "weather_adapter_cache_hits_total",
    "Total forecast cache hits",
)

CACHE_MISSES_TOTAL = Counter(
    "weather_adapter_cache_misses_total",
    "Total forecast cache misses",
)

LAST_SUCCESSFUL_REFRESH_TIMESTAMP = Gauge(
    "weather_adapter_last_successful_refresh_timestamp_seconds",
    "Unix timestamp of the last successful NWS refresh",
)


def _is_cache_valid() -> bool:
    fetched_at = _cache.get("fetched_at")

    if fetched_at is None:
        return False

    expires_at = fetched_at + timedelta(minutes=CACHE_TTL_MINUTES)
    return datetime.now(timezone.utc) < expires_at


def _cache_expires_at() -> datetime | None:
    fetched_at = _cache.get("fetched_at")

    if fetched_at is None:
        return None

    return fetched_at + timedelta(minutes=CACHE_TTL_MINUTES)


async def _fetch_nws_forecast() -> dict[str, Any]:
    headers = {
        "User-Agent": "annuminas-weather-adapter/0.1",
        "Accept": "application/geo+json",
    }

    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(NWS_FORECAST_URL, headers=headers)
        response.raise_for_status()
        return response.json()


def _friendly_day_name(start_time: str, index: int) -> str:
    if index == 0:
        return "Today"

    dt = datetime.fromisoformat(start_time)
    return dt.strftime("%a").upper()


def _forecast_emoji(short_forecast: str) -> str:
    forecast = short_forecast.lower()

    if "thunderstorm" in forecast:
        return "⛈️"

    if "snow" in forecast:
        return "❄️"

    if "sleet" in forecast or "freezing rain" in forecast:
        return "🌨️"

    if "rain" in forecast or "showers" in forecast:
        return "🌧️"

    if "fog" in forecast:
        return "🌫️"

    if "windy" in forecast:
        return "💨"

    if "mostly sunny" in forecast or "partly sunny" in forecast:
        return "🌤️"

    if "partly cloudy" in forecast:
        return "⛅"

    if "mostly cloudy" in forecast:
        return "🌥️"

    if "cloudy" in forecast or "overcast" in forecast:
        return "☁️"

    if "sunny" in forecast:
        return "☀️"

    if "clear" in forecast:
        return "🌙"

    return "❔"


def _pair_daily_periods(raw: dict[str, Any]) -> list[dict[str, Any]]:
    periods = raw.get("properties", {}).get("periods", [])

    daily: list[dict[str, Any]] = []
    i = 0

    while i < len(periods):
        day_period = periods[i]
        night_period = periods[i + 1] if i + 1 < len(periods) else None

        if not day_period.get("isDaytime", False):
            i += 1
            continue

        short_forecast = day_period.get("shortForecast", "")
        rain = day_period.get("probabilityOfPrecipitation", {}).get("value")

        daily.append(
            {
                "day": _friendly_day_name(day_period["startTime"], len(daily)),
                "date": day_period["startTime"].split("T")[0],
                "high": day_period.get("temperature"),
                "low": night_period.get("temperature") if night_period else None,
                "temperatureUnit": day_period.get("temperatureUnit", "F"),
                "forecast": short_forecast,
                "detailedForecast": day_period.get("detailedForecast"),
                "rain": rain if rain is not None else 0,
                "wind": f'{day_period.get("windDirection", "")} {day_period.get("windSpeed", "")}'.strip(),
                "icon": day_period.get("icon"),
                "emoji": _forecast_emoji(short_forecast),
            }
        )

        i += 2

    return daily


async def _get_forecast() -> dict[str, Any]:
    if _is_cache_valid():
        CACHE_HITS_TOTAL.inc()
        return {
            "raw": _cache["raw"],
            "daily": _cache["daily"],
            "fetched_at": _cache["fetched_at"],
        }

    CACHE_MISSES_TOTAL.inc()

    try:
        with NWS_REFRESH_DURATION_SECONDS.time():
            raw = await _fetch_nws_forecast()

        daily = _pair_daily_periods(raw)
        fetched_at = datetime.now(timezone.utc)

        _cache["raw"] = raw
        _cache["daily"] = daily
        _cache["fetched_at"] = fetched_at

        LAST_SUCCESSFUL_REFRESH_TIMESTAMP.set(fetched_at.timestamp())
        NWS_REFRESH_TOTAL.labels(result="success").inc()

        logger.info("Successfully refreshed NWS forecast")

    except httpx.HTTPError:
        NWS_REFRESH_TOTAL.labels(result="failure").inc()
        logger.exception("Failed to refresh NWS forecast")
        raise

    return {
        "raw": raw,
        "daily": daily,
        "fetched_at": _cache["fetched_at"],
    }


def _render_forecast_html(forecast: list[dict[str, Any]], fetched_at: datetime) -> str:
    cards = []

    for day in forecast[:8]:
        cards.append(
            f"""
            <section class="card">
              <div class="day">{escape(str(day.get("day", "")))}</div>
              <div class="emoji">{escape(str(day.get("emoji", "❔")))}</div>
              <div class="temps">
                <span class="high">{day.get("high")}°</span>
                <span class="separator">|</span>
                <span class="low">{day.get("low")}°</span>
              </div>
            </section>
            """
        )

    updated = (
        fetched_at.astimezone(DISPLAY_TIMEZONE)
        .strftime("%I:%M %p")
        .lstrip("0")
    )

    return f"""
    <!doctype html>
    <html>
      <head>
        <meta charset="utf-8" />
        <meta http-equiv="refresh" content="300" />
        <style>
          html, body {{
            margin: 0;
            width: 100%;
            height: 100%;
            background: #333333;
            color: #f5f5f5;
            font-family: Inter, Arial, sans-serif;
            overflow: hidden;
          }}

          body {{
            box-sizing: border-box;
            padding: 22px 24px 34px 24px;
          }}

        .wrap {{
            width: 100%;
            height: 100%;

            display: flex;
            justify-content: space-evenly;
            align-items: center;
            gap: 18px;
        }}

        .card {{
            min-width: 0;

            flex: 0 0 auto;

            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
        }}

          .day {{
            font-size: 36px;
            font-weight: 300;
            letter-spacing: 1px;
            line-height: 1;
            text-align: center;
            white-space: nowrap;
          }}

          .emoji {{
            margin-top: 24px;
            font-size: 74px;
            line-height: 1;
            text-align: center;
          }}

          .temps {{
            margin-top: 22px;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
            line-height: 1;
            white-space: nowrap;
          }}

          .high {{
            font-size: 40px;
            font-weight: 700;
          }}

          .low {{
            font-size: 40px;
            font-weight: 300;
          }}

          .separator {{
            color: #ffffff;
            opacity: 0.9;
            font-size: 42px;
            font-weight: 200;
          }}

          .meta {{
            margin-top: 18px;
            display: flex;
            flex-direction: column;
            gap: 6px;
            font-size: 15px;
            color: #e5e5e5;
            text-align: center;
            white-space: nowrap;
          }}

          .footer {{
            position: fixed;
            bottom: 8px;
            right: 18px;
            color: #cfcfcf;
            font-size: 16px;
            font-weight: 300;
          }}
        </style>
      </head>
      <body>
        <main class="wrap">
          {"".join(cards)}
        </main>
        <div class="footer">Updated {escape(updated)}</div>
      </body>
    </html>
    """


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics")
async def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/forecast/daily")
async def forecast_daily() -> dict[str, Any]:
    try:
        forecast = await _get_forecast()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"NWS request failed: {exc}") from exc

    expires_at = _cache_expires_at()

    return {
        "fetchedAt": forecast["fetched_at"].isoformat(),
        "expiresAt": expires_at.isoformat() if expires_at else None,
        "cacheTtlMinutes": CACHE_TTL_MINUTES,
        "forecast": forecast["daily"],
    }


@app.get("/forecast/raw")
async def forecast_raw() -> dict[str, Any]:
    try:
        forecast = await _get_forecast()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"NWS request failed: {exc}") from exc

    expires_at = _cache_expires_at()

    return {
        "fetchedAt": forecast["fetched_at"].isoformat(),
        "expiresAt": expires_at.isoformat() if expires_at else None,
        "raw": forecast["raw"],
    }


@app.get("/forecast/view", response_class=HTMLResponse)
async def forecast_view() -> HTMLResponse:
    try:
        forecast = await _get_forecast()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"NWS request failed: {exc}") from exc

    html = _render_forecast_html(
        forecast=forecast["daily"],
        fetched_at=forecast["fetched_at"],
    )

    return HTMLResponse(content=html)