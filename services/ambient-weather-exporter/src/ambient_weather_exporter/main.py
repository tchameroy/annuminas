import asyncio
import os
import re
import time
import logging

from aioambient import API
from prometheus_client import Counter, Gauge, start_http_server

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(message)s",
)

logger = logging.getLogger(__name__)


POLL_INTERVAL_SECONDS = int(os.getenv("POLL_INTERVAL_SECONDS", "60"))
METRICS_PORT = int(os.getenv("METRICS_PORT", "8000"))


temperature_f = Gauge(
    "ambient_weather_temperature_f",
    "Ambient Weather temperature in Fahrenheit",
    ["sensor"],
)

humidity_percent = Gauge(
    "ambient_weather_humidity_percent",
    "Ambient Weather relative humidity percentage",
    ["sensor"],
)

feels_like_f = Gauge(
    "ambient_weather_feels_like_f",
    "Ambient Weather feels-like temperature in Fahrenheit",
    ["sensor"],
)

dew_point_f = Gauge(
    "ambient_weather_dew_point_f",
    "Ambient Weather dew point in Fahrenheit",
    ["sensor"],
)

rainfall_inches = Gauge(
    "ambient_weather_rainfall_inches",
    "Ambient Weather rainfall totals in inches",
    ["period"],
)

wind_speed_mph = Gauge(
    "ambient_weather_wind_speed_mph",
    "Ambient Weather wind speed in miles per hour",
)

wind_gust_mph = Gauge(
    "ambient_weather_wind_gust_mph",
    "Ambient Weather wind gust in miles per hour",
)

wind_direction_degrees = Gauge(
    "ambient_weather_wind_direction_degrees",
    "Ambient Weather wind direction in degrees",
)

ambient_weather_up = Gauge(
    "ambient_weather_up",
    "Whether the last Ambient Weather API scrape succeeded",
)

scrape_duration_seconds = Gauge(
    "ambient_weather_scrape_duration_seconds",
    "Duration of the last Ambient Weather API scrape in seconds",
)

scrape_errors_total = Counter(
    "ambient_weather_scrape_errors_total",
    "Total Ambient Weather API scrape errors",
)

last_successful_scrape = Gauge(
    "ambient_weather_last_successful_scrape_timestamp_seconds",
    "Unix timestamp of the last successful Ambient Weather API scrape",
)


def sensor_label_from_suffix(suffix: str) -> str:
    return "indoor" if suffix == "in" else suffix


def update_metrics(device: dict) -> None:
    data = device.get("lastData", {})

    for key, value in data.items():
        temp_match = re.fullmatch(r"temp(\d+|in)f", key)
        if temp_match:
            temperature_f.labels(
                sensor=sensor_label_from_suffix(temp_match.group(1))
            ).set(value)
            continue

        humidity_match = re.fullmatch(r"humidity(\d+|in)", key)
        if humidity_match:
            humidity_percent.labels(
                sensor=sensor_label_from_suffix(humidity_match.group(1))
            ).set(value)
            continue

        feels_like_match = re.fullmatch(r"feelsLike(\d+|in)", key)
        if feels_like_match:
            feels_like_f.labels(
                sensor=sensor_label_from_suffix(feels_like_match.group(1))
            ).set(value)
            continue

        dew_point_match = re.fullmatch(r"dewPoint(\d+|in)", key)
        if dew_point_match:
            dew_point_f.labels(
                sensor=sensor_label_from_suffix(dew_point_match.group(1))
            ).set(value)
            continue

    rain_mappings = {
        "hourlyrainin": "hourly",
        "eventrainin": "event",
        "dailyrainin": "daily",
        "weeklyrainin": "weekly",
        "monthlyrainin": "monthly",
        "yearlyrainin": "yearly",
    }

    for field, period in rain_mappings.items():
        if field in data:
            rainfall_inches.labels(period=period).set(data[field])

    if "windspeedmph" in data:
        wind_speed_mph.set(data["windspeedmph"])

    if "windgustmph" in data:
        wind_gust_mph.set(data["windgustmph"])

    if "winddir" in data:
        wind_direction_degrees.set(data["winddir"])


async def poll_forever() -> None:
    api = API(
        os.environ["AMBIENT_APPLICATION_KEY"],
        os.environ["AMBIENT_API_KEY"],
    )

    while True:
        start = time.monotonic()

        try:
            devices = await api.get_devices()
            logger.info("Successfully scraped %d Ambient Weather device(s)", len(devices))

            for device in devices:
                update_metrics(device)

            ambient_weather_up.set(1)
            last_successful_scrape.set(time.time())

        except Exception:
            logger.exception("Ambient Weather scrape failed")
            ambient_weather_up.set(0)
            scrape_errors_total.inc()

        finally:
            elapsed = time.monotonic() - start
            scrape_duration_seconds.set(elapsed)

            sleep_time = max(0, POLL_INTERVAL_SECONDS - elapsed)
            await asyncio.sleep(sleep_time)


def main() -> None:
    logger.info("Starting Ambient Weather exporter")
    logger.info("Metrics server listening on port %d", METRICS_PORT)
    logger.info("Polling Ambient Weather API every %d seconds", POLL_INTERVAL_SECONDS)

    start_http_server(METRICS_PORT)
    asyncio.run(poll_forever())


if __name__ == "__main__":
    main()