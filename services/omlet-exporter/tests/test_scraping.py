import unittest
from unittest.mock import Mock, patch

import requests
from prometheus_client import Gauge, REGISTRY
from omlet_exporter.main import BoundedSmartCoopClient, OmletExporter


class ScrapeTests(unittest.TestCase):
    def setUp(self):
        self.exporter = OmletExporter("test-key")

    def tearDown(self):
        for metric in vars(self.exporter).values():
            if isinstance(metric, Gauge):
                REGISTRY.unregister(metric)

    def test_success_keeps_previous_values_during_collection(self):
        exporter = self.exporter
        exporter.device_info.labels("coop").set(1)
        exporter.api_up.set(1)
        exporter.omlet = Mock()
        exporter.omlet.get_devices.return_value = [object()]

        def collect(_):
            self.assertEqual(REGISTRY.get_sample_value("omlet_device_info", {"device_name": "coop"}), 1)
            self.assertEqual(REGISTRY.get_sample_value("omlet_api_up"), 1)

        exporter.collect_device = collect
        exporter.scrape_once()
        self.assertEqual(REGISTRY.get_sample_value("omlet_api_up"), 1)

    def test_failure_clears_stale_values_and_next_scrape_recovers(self):
        exporter = self.exporter
        exporter.device_info.labels("coop").set(1)
        exporter.omlet = Mock()
        exporter.omlet.get_devices.side_effect = [requests.Timeout(), []]
        with self.assertRaises(requests.Timeout):
            exporter.scrape_once()
        self.assertEqual(REGISTRY.get_sample_value("omlet_api_up"), 0)
        self.assertIsNone(REGISTRY.get_sample_value("omlet_device_info", {"device_name": "coop"}))
        exporter.scrape_once()
        self.assertEqual(REGISTRY.get_sample_value("omlet_api_up"), 1)

    def test_http_request_is_bounded(self):
        with patch("omlet_exporter.main.requests.get") as get:
            BoundedSmartCoopClient("test-key").get("device")
            self.assertEqual(get.call_args.kwargs["timeout"], (5, 15))


if __name__ == "__main__":
    unittest.main()
