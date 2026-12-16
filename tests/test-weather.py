"""Offline tests for Theme Studio weather. No GTK session required."""
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import Mock, patch

api = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                        "packages/sysvoid-control/usr/bin/sysvoid-themes"))
city = json.dumps(["Boston", 42.36, -71.06])


class WeatherTest(unittest.TestCase):
    def test_conditions(self):
        forecast = api["forecast"]
        for code, expected in [(0, "Still"), (45, "Still"), (53, "Rain"), (67, "Rain"),
                               (95, "Rain"), (71, "Snow"), (86, "Snow")]:
            for day in (0, 1):
                data = dict(weather_code=code, is_day=day, time=1000)
                with patch.dict(forecast.__globals__, request=lambda *a, **kw: {"current": data}):
                    result = forecast(city)
                self.assertEqual(result["fog"], code == 45)
                self.assertEqual(result["sunny"], code == 0)
                self.assertEqual(result["effect"], expected)
                self.assertEqual(result["day"], bool(day))

    def test_solar_times(self):
        forecast = api["forecast"]
        data = dict(current=dict(weather_code=0, is_day=1, time=20000),
                    daily=dict(sunrise=[17000], sunset=[60000]))
        with patch.dict(forecast.__globals__, request=Mock(return_value=data)):
            result = forecast(city)
        self.assertEqual((result["sunrise"], result["sunset"]), (17000, 60000))

    def test_location(self):
        cities = api["cities"]
        row = dict(name="Boston", latitude=42.358, longitude=-71.059, country="US")
        with patch.dict(cities.__globals__, request=Mock(return_value={"results": [row]})):
            self.assertEqual(cities("Boston"), [("Boston, US", 42.36, -71.06)])
        self.assertNotIn("city", api["DEFAULT"])
        with self.assertRaises(ValueError):
            api["forecast"](json.dumps(["Bad", 100, 0]))


if __name__ == "__main__":
    unittest.main()
