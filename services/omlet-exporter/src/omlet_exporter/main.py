import logging
import os
import time
from datetime import datetime
from typing import Any, Optional

import requests
from prometheus_client import Gauge, start_http_server
from smartcoop.api.omlet import Omlet
from smartcoop.client import SmartCoopClient


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)


def get_required_env(name: str) -> str:
    value = os.getenv(name)

    if not value:
        raise RuntimeError(f"{name} environment variable is required")

    return value


def safe_str(value: Any) -> str:
    if value is None:
        return "unknown"

    return str(value)


def bool_to_int(value: Any) -> int:
    if isinstance(value, bool):
        return 1 if value else 0

    if value is None:
        return 0

    if isinstance(value, str):
        return 1 if value.lower() in ("true", "1", "yes", "on") else 0

    return 1 if bool(value) else 0


def parse_timestamp(value: Optional[str]) -> float:
    if not value:
        return 0

    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0


class BoundedSmartCoopClient(SmartCoopClient):
    """Use bounded, read-only SDK requests so an outage cannot freeze polling."""

    def get(self, endpoint, params=None):
        response = requests.get(
            f"{self.base_url}/{endpoint}",
            headers=self._get_headers(),
            params=params,
            timeout=(5, 15),
        )
        response.raise_for_status()
        return response.json()


class OmletExporter:
    def __init__(self, api_key: str):
        client = BoundedSmartCoopClient(client_secret=api_key)
        self.omlet = Omlet(client)

        self.api_up = Gauge(
            "omlet_api_up",
            "Whether the Omlet API scrape succeeded.",
        )

        self.last_scrape_timestamp = Gauge(
            "omlet_last_scrape_timestamp_seconds",
            "Unix timestamp of the last Omlet scrape attempt.",
        )

        self.device_info = Gauge(
            "omlet_device_info",
            "Omlet device metadata.",
            ["device_name"],
        )

        self.device_last_scrape_success = Gauge(
            "omlet_device_last_scrape_success",
            "Whether the last scrape for this device succeeded.",
            ["device_name"],
        )

        self.device_battery_level_percent = Gauge(
            "omlet_device_battery_level_percent",
            "Omlet device battery level percent.",
            ["device_name"],
        )

        self.device_uptime_seconds = Gauge(
            "omlet_device_uptime_seconds",
            "Omlet device uptime in seconds.",
            ["device_name"],
        )

        self.device_power_source = Gauge(
            "omlet_device_power_source",
            "Omlet device power source as a labeled state.",
            ["device_name", "power_source"],
        )

        self.device_wifi_strength = Gauge(
            "omlet_device_wifi_strength_dbm",
            "Omlet device Wi-Fi signal strength in dBm.",
            ["device_name"],
        )

        self.door_state = Gauge(
            "omlet_door_state",
            "Current Omlet door state. 1=open, 0=closed.",
            ["device_name"],
        )

        self.door_fault = Gauge(
            "omlet_door_fault",
            "Omlet door fault as a labeled state.",
            ["device_name", "fault"],
        )

        self.door_fault_present = Gauge(
            "omlet_door_fault_present",
            "Whether the Omlet door currently reports a fault.",
            ["device_name"],
        )

        self.door_light_level = Gauge(
            "omlet_door_light_level",
            "Omlet door light level.",
            ["device_name"],
        )

        self.door_last_open_timestamp_seconds = Gauge(
            "omlet_door_last_open_timestamp_seconds",
            "Unix timestamp of the last door open time.",
            ["device_name"],
        )

        self.door_last_close_timestamp_seconds = Gauge(
            "omlet_door_last_close_timestamp_seconds",
            "Unix timestamp of the last door close time.",
            ["device_name"],
        )

        self.light_state = Gauge(
            "omlet_light_state",
            "Omlet light state as a labeled state.",
            ["device_name", "state"],
        )

        self.config_general_numeric = Gauge(
            "omlet_config_general_numeric",
            "Numeric Omlet general configuration values.",
            ["device_name", "field"],
        )

        self.config_general_bool = Gauge(
            "omlet_config_general_bool",
            "Boolean Omlet general configuration values.",
            ["device_name", "field"],
        )

        self.config_general_info = Gauge(
            "omlet_config_general_info",
            "String Omlet general configuration values.",
            ["device_name", "field", "value"],
        )

        self.config_connectivity_wifi_state = Gauge(
            "omlet_config_connectivity_wifi_state",
            "Configured Omlet Wi-Fi state.",
            ["device_name", "wifi_state"],
        )

        self.config_door_numeric = Gauge(
            "omlet_config_door_numeric",
            "Numeric Omlet door configuration values.",
            ["device_name", "field"],
        )

        self.config_door_info = Gauge(
            "omlet_config_door_info",
            "String Omlet door configuration values.",
            ["device_name", "field", "value"],
        )

        self.config_light_numeric = Gauge(
            "omlet_config_light_numeric",
            "Numeric Omlet light configuration values.",
            ["device_name", "field"],
        )

        self.config_light_info = Gauge(
            "omlet_config_light_info",
            "String Omlet light configuration values.",
            ["device_name", "field", "value"],
        )

        self.action_available = Gauge(
            "omlet_action_available",
            "Whether an Omlet device action is available.",
            ["device_name", "action"],
        )

        self.action_pending = Gauge(
            "omlet_action_pending",
            "Whether an Omlet device action is pending.",
            ["device_name", "action"],
        )

    def clear_device_metrics(self) -> None:
        # Drop obsolete label values and avoid presenting old data as current.
        for metric in vars(self).values():
            if isinstance(metric, Gauge) and metric not in (
                self.api_up, self.last_scrape_timestamp
            ):
                metric.clear()

    def scrape_once(self) -> None:
        self.last_scrape_timestamp.set(time.time())
        try:
            devices = self.omlet.get_devices()
            for device in devices:
                self.collect_device(device)
            self.api_up.set(1)
        except Exception:
            self.api_up.set(0)
            self.clear_device_metrics()
            raise

    def collect_device(self, device: Any) -> None:
        device_name = safe_str(device.name)
        labels = [device_name]

        self.device_info.labels(*labels).set(1)
        self.device_last_scrape_success.labels(*labels).set(1)

        self.collect_state_general(labels, device.state.general)
        self.collect_state_connectivity(labels, device.state.connectivity)

        if device.state.door is not None:
            self.collect_state_door(labels, device.state.door)

        if device.state.light is not None:
            self.collect_state_light(labels, device.state.light)

        self.collect_config_general(labels, device.configuration.general)
        self.collect_config_connectivity(labels, device.configuration.connectivity)

        if device.configuration.door is not None:
            self.collect_config_door(labels, device.configuration.door)

        if device.configuration.light is not None:
            self.collect_config_light(labels, device.configuration.light)

        self.collect_actions(labels, device.actions)

    def collect_state_general(self, labels: list[str], general: Any) -> None:
        self.device_battery_level_percent.labels(*labels).set(general.batteryLevel)
        self.device_uptime_seconds.labels(*labels).set(general.uptime)

        self.device_power_source.labels(
            *labels,
            safe_str(general.powerSource).lower(),
        ).set(1)

    def collect_state_connectivity(self, labels: list[str], connectivity: Any) -> None:
        try:
            wifi_strength = float(connectivity.wifiStrength)
        except (TypeError, ValueError):
            wifi_strength = 0

        self.device_wifi_strength.labels(*labels).set(wifi_strength)

    def collect_state_door(self, labels: list[str], door: Any) -> None:
        state = safe_str(door.state).lower()
        fault = safe_str(door.fault).lower()

        if state == "open":
            self.door_state.labels(*labels).set(1)
        elif state == "closed":
            self.door_state.labels(*labels).set(0)
        else:
            logging.warning("Unknown door state '%s'", state)

        self.door_fault.labels(*labels, fault).set(1)
        self.door_fault_present.labels(*labels).set(
            0 if fault in ("", "none", "no_fault", "unknown") else 1
        )

        self.door_light_level.labels(*labels).set(door.lightLevel)
        self.door_last_open_timestamp_seconds.labels(*labels).set(
            parse_timestamp(door.lastOpenTime)
        )
        self.door_last_close_timestamp_seconds.labels(*labels).set(
            parse_timestamp(door.lastCloseTime)
        )

    def collect_state_light(self, labels: list[str], light: Any) -> None:
        self.light_state.labels(
            *labels,
            safe_str(light.state).lower(),
        ).set(1)

    def collect_config_general(self, labels: list[str], general: Any) -> None:
        for field in [
            "updateFrequency",
            "pollFreq",
            "stayAliveTime",
            "statusUpdatePeriod",
        ]:
            value = getattr(general, field, None)
            if value is not None:
                self.config_general_numeric.labels(*labels, field).set(value)

        for field in [
            "overnightSleepEnable",
            "useDst",
        ]:
            value = getattr(general, field, None)
            if value is not None:
                self.config_general_bool.labels(*labels, field).set(bool_to_int(value))

        for field in [
            "timezone",
            "language",
            "overnightSleepStart",
            "overnightSleepEnd",
        ]:
            value = getattr(general, field, None)
            if value is not None:
                self.config_general_info.labels(*labels, field, safe_str(value)).set(1)

    def collect_config_connectivity(self, labels: list[str], connectivity: Any) -> None:
        self.config_connectivity_wifi_state.labels(
            *labels,
            safe_str(connectivity.wifiState).lower(),
        ).set(1)

    def collect_config_door(self, labels: list[str], door: Any) -> None:
        for field in [
            "openDelay",
            "openLightLevel",
            "closeDelay",
            "closeLightLevel",
        ]:
            value = getattr(door, field, None)
            if value is not None:
                self.config_door_numeric.labels(*labels, field).set(value)

        for field in [
            "doorType",
            "openMode",
            "openTime",
            "closeMode",
            "closeTime",
        ]:
            value = getattr(door, field, None)
            if value is not None:
                self.config_door_info.labels(*labels, field, safe_str(value)).set(1)

    def collect_config_light(self, labels: list[str], light: Any) -> None:
        for field in [
            "minutesBeforeClose",
            "maxOnTime",
            "equipped",
        ]:
            value = getattr(light, field, None)
            if value is not None:
                self.config_light_numeric.labels(*labels, field).set(value)

        for field in [
            "mode",
        ]:
            value = getattr(light, field, None)
            if value is not None:
                self.config_light_info.labels(*labels, field, safe_str(value)).set(1)

    def collect_actions(self, labels: list[str], actions: list[Any]) -> None:
        for action in actions:
            action_name = safe_str(action.name).lower()

            self.action_available.labels(*labels, action_name).set(1)
            self.action_pending.labels(*labels, action_name).set(
                bool_to_int(getattr(action, "pending", None))
            )


def main() -> None:
    api_key = get_required_env("OMLET_API_KEY")
    exporter_port = int(os.getenv("EXPORTER_PORT", "8000"))
    poll_interval_seconds = int(os.getenv("POLL_INTERVAL_SECONDS", "60"))

    logging.info("Starting Omlet exporter on port %s", exporter_port)
    start_http_server(exporter_port)

    exporter = OmletExporter(api_key=api_key)

    while True:
        try:
            exporter.scrape_once()
            logging.info("Omlet scrape completed")
        except Exception:
            logging.exception("Omlet scrape failed")

        time.sleep(poll_interval_seconds)


if __name__ == "__main__":
    main()