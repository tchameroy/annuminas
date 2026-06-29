import asyncio
import logging
import os
import re
import time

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

lightning_strikes = Gauge(
    "ambient_weather_lightning_strikes",
    "Ambient Weather lightning strike count",
    ["period"],
)

lightning_distance_miles = Gauge(
    "ambient_weather_lightning_distance_miles",
    "Distance to last detected lightning strike in miles",
)

lightning_last_strike_timestamp_seconds = Gauge(
    "ambient_weather_lightning_last_strike_timestamp_seconds",
    "Unix timestamp of the last detected lightning strike",
)

lightning_battery = Gauge(
    "ambient_weather_lightning_battery",
    "Ambient Weather reported lightning sensor battery status",
)


def sensor_label_from_suffix(suffix: str) -> str:
    if suffix == "in":
        default_label = "indoor"
        env_var = "AMBIENT_SENSOR_IN_NAME"
    else:
        default_label = suffix
        env_var = f"AMBIENT_SENSOR_{suffix}_NAME"

    return os.getenv(env_var, default_label)


def outdoor_sensor_label() -> str:
    return os.getenv("AMBIENT_SENSOR_OUTDOOR_NAME", "outdoor")


def update_metrics(device: dict) -> None:
    data = device.get("lastData", {})
    # logger.info("Ambient Weather API response:")

    # for key in sorted(data.keys()):
    #     logger.info("  %-24s %s", key, data[key])

    if "tempf" in data:
        temperature_f.labels(sensor=outdoor_sensor_label()).set(data["tempf"])

    if "humidity" in data:
        humidity_percent.labels(sensor=outdoor_sensor_label()).set(data["humidity"])

    if "feelsLike" in data:
        feels_like_f.labels(sensor=outdoor_sensor_label()).set(data["feelsLike"])

    if "dewPoint" in data:
        dew_point_f.labels(sensor=outdoor_sensor_label()).set(data["dewPoint"])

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
    
    if "lightning_hour" in data:
        lightning_strikes.labels(period="hourly").set(data["lightning_hour"])

    if "lightning_day" in data:
        lightning_strikes.labels(period="daily").set(data["lightning_day"])

    if "lightning_distance" in data:
        lightning_distance_miles.set(data["lightning_distance"])

    if "lightning_time" in data:
        lightning_last_strike_timestamp_seconds.set(data["lightning_time"] / 1000)

    if "batt_lightning" in data:
        lightning_battery.set(data["batt_lightning"])


def log_sensor_aliases() -> None:
    logger.info("Sensor alias defaults and overrides:")
    logger.info("  outdoor -> %s", outdoor_sensor_label())
    logger.info("  in -> %s", sensor_label_from_suffix("in"))

    for sensor_number in range(1, 9):
        sensor_id = str(sensor_number)
        logger.info("  %s -> %s", sensor_id, sensor_label_from_suffix(sensor_id))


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
    log_sensor_aliases()

    start_http_server(METRICS_PORT)
    asyncio.run(poll_forever())


if __name__ == "__main__":
    main()