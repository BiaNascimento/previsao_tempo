"""
Unit tests for weather.py
All HTTP calls are mocked — no real network requests are made.
"""

import unittest
from unittest.mock import MagicMock, patch

import requests

import weather
from weather import (
    WEEKDAYS,
    WMO_MAP,
    _parse_time,
    _resolve_wmo,
    geocode,
    get_weather,
)

# ---------------------------------------------------------------------------
# Shared mock payloads
# ---------------------------------------------------------------------------

MOCK_GEO_FOUND = {
    "results": [
        {
            "name": "São Paulo",
            "country": "Brasil",
            "latitude": -23.5505,
            "longitude": -46.6333,
            "timezone": "America/Sao_Paulo",
        }
    ]
}

MOCK_GEO_NOT_FOUND = {}

MOCK_FORECAST = {
    "current": {
        "temperature_2m": 24.5,
        "apparent_temperature": 26.1,
        "relative_humidity_2m": 68,
        "weather_code": 2,
        "wind_speed_10m": 12.3,
        "precipitation": 0.0,
        "is_day": 1,
    },
    "daily": {
        "time": [
            "2026-07-03", "2026-07-04", "2026-07-05",
            "2026-07-06", "2026-07-07", "2026-07-08",
        ],
        "weather_code": [2, 61, 63, 0, 1, 80],
        "temperature_2m_max": [28.0, 26.0, 25.5, 30.0, 29.5, 27.0],
        "temperature_2m_min": [18.0, 17.5, 16.0, 20.0, 19.0, 17.0],
        "precipitation_sum": [0.0, 5.5, 8.2, 0.0, 0.1, 12.0],
        "wind_speed_10m_max": [15.0, 18.0, 20.0, 10.0, 12.0, 22.0],
        "sunrise": [
            "2026-07-03T06:15", "2026-07-04T06:16", "2026-07-05T06:17",
            "2026-07-06T06:18", "2026-07-07T06:19", "2026-07-08T06:20",
        ],
        "sunset": [
            "2026-07-03T17:48", "2026-07-04T17:49", "2026-07-05T17:50",
            "2026-07-06T17:51", "2026-07-07T17:52", "2026-07-08T17:53",
        ],
    },
}


def _mock_response(json_data, status_code=200):
    mock = MagicMock(spec=requests.Response)
    mock.status_code = status_code
    mock.json.return_value = json_data
    mock.raise_for_status.return_value = None
    return mock


# ---------------------------------------------------------------------------
# _parse_time
# ---------------------------------------------------------------------------

class TestParseTime(unittest.TestCase):

    def test_iso_datetime_returns_hhmm(self):
        self.assertEqual(_parse_time("2026-07-04T06:45"), "06:45")

    def test_iso_datetime_with_seconds_truncated(self):
        self.assertEqual(_parse_time("2026-07-04T06:45:30"), "06:45")

    def test_plain_time_returned_unchanged(self):
        self.assertEqual(_parse_time("17:48"), "17:48")

    def test_midnight(self):
        self.assertEqual(_parse_time("2026-01-01T00:00"), "00:00")

    def test_single_digit_hour_preserved(self):
        self.assertEqual(_parse_time("2026-07-04T05:33"), "05:33")


# ---------------------------------------------------------------------------
# _resolve_wmo
# ---------------------------------------------------------------------------

class TestResolveWmo(unittest.TestCase):

    def test_code_0_clear_day(self):
        desc, slug = _resolve_wmo(0, is_day=True)
        self.assertEqual(desc, "Céu limpo")
        self.assertEqual(slug, "clear-day")

    def test_code_0_clear_night(self):
        desc, slug = _resolve_wmo(0, is_day=False)
        self.assertEqual(desc, "Céu limpo")
        self.assertEqual(slug, "clear-night")

    def test_code_1_partly_cloudy_day(self):
        _, slug = _resolve_wmo(1, is_day=True)
        self.assertEqual(slug, "partly-cloudy-day")

    def test_code_2_partly_cloudy_night(self):
        _, slug = _resolve_wmo(2, is_day=False)
        self.assertEqual(slug, "partly-cloudy-night")

    def test_code_3_overcast(self):
        desc, slug = _resolve_wmo(3, is_day=True)
        self.assertEqual(desc, "Nublado")
        self.assertEqual(slug, "overcast")

    def test_code_45_fog_day(self):
        _, slug = _resolve_wmo(45, is_day=True)
        self.assertEqual(slug, "fog-day")

    def test_code_45_fog_night(self):
        _, slug = _resolve_wmo(45, is_day=False)
        self.assertEqual(slug, "fog-night")

    def test_code_51_drizzle(self):
        desc, slug = _resolve_wmo(51, is_day=True)
        self.assertIn("Garoa", desc)
        self.assertEqual(slug, "drizzle")

    def test_code_61_rain(self):
        desc, slug = _resolve_wmo(61, is_day=True)
        self.assertIn("Chuva", desc)
        self.assertEqual(slug, "rain")

    def test_code_71_snow(self):
        desc, slug = _resolve_wmo(71, is_day=True)
        self.assertIn("Neve", desc)
        self.assertEqual(slug, "snow")

    def test_code_80_rain_showers_day(self):
        _, slug = _resolve_wmo(80, is_day=True)
        self.assertEqual(slug, "partly-cloudy-day-rain")

    def test_code_80_rain_showers_night(self):
        _, slug = _resolve_wmo(80, is_day=False)
        self.assertEqual(slug, "partly-cloudy-night-rain")

    def test_code_85_snow_showers_day(self):
        _, slug = _resolve_wmo(85, is_day=True)
        self.assertEqual(slug, "partly-cloudy-day-snow")

    def test_code_95_thunderstorm_day(self):
        desc, slug = _resolve_wmo(95, is_day=True)
        self.assertIn("Trovoada", desc)
        self.assertEqual(slug, "thunderstorms-day")

    def test_code_95_thunderstorm_night(self):
        _, slug = _resolve_wmo(95, is_day=False)
        self.assertEqual(slug, "thunderstorms-night")

    def test_code_96_thunderstorm_hail_day(self):
        desc, slug = _resolve_wmo(96, is_day=True)
        self.assertIn("granizo", desc.lower())
        self.assertEqual(slug, "thunderstorms-day-rain")

    def test_code_99_thunderstorm_hail_night(self):
        _, slug = _resolve_wmo(99, is_day=False)
        self.assertEqual(slug, "thunderstorms-night-rain")

    def test_unknown_code_returns_fallback_non_empty(self):
        desc, slug = _resolve_wmo(999, is_day=True)
        self.assertIsInstance(desc, str)
        self.assertGreater(len(desc), 0)
        self.assertIsInstance(slug, str)
        self.assertGreater(len(slug), 0)

    def test_all_defined_codes_have_non_empty_day_and_night_slugs(self):
        for code in WMO_MAP:
            with self.subTest(code=code):
                desc_day, slug_day = _resolve_wmo(code, is_day=True)
                desc_night, slug_night = _resolve_wmo(code, is_day=False)
                self.assertTrue(desc_day, f"code {code}: empty day description")
                self.assertTrue(slug_day, f"code {code}: empty day slug")
                self.assertTrue(desc_night, f"code {code}: empty night description")
                self.assertTrue(slug_night, f"code {code}: empty night slug")


# ---------------------------------------------------------------------------
# geocode
# ---------------------------------------------------------------------------

class TestGeocode(unittest.TestCase):

    @patch("weather.requests.get")
    def test_success_returns_dict(self, mock_get):
        mock_get.return_value = _mock_response(MOCK_GEO_FOUND)
        result = geocode("São Paulo")
        self.assertIsNotNone(result)

    @patch("weather.requests.get")
    def test_success_returns_correct_name(self, mock_get):
        mock_get.return_value = _mock_response(MOCK_GEO_FOUND)
        result = geocode("São Paulo")
        self.assertEqual(result["name"], "São Paulo")

    @patch("weather.requests.get")
    def test_success_returns_correct_country(self, mock_get):
        mock_get.return_value = _mock_response(MOCK_GEO_FOUND)
        result = geocode("São Paulo")
        self.assertEqual(result["country"], "Brasil")

    @patch("weather.requests.get")
    def test_success_returns_coordinates(self, mock_get):
        mock_get.return_value = _mock_response(MOCK_GEO_FOUND)
        result = geocode("São Paulo")
        self.assertAlmostEqual(result["latitude"], -23.5505, places=3)
        self.assertAlmostEqual(result["longitude"], -46.6333, places=3)

    @patch("weather.requests.get")
    def test_success_returns_timezone(self, mock_get):
        mock_get.return_value = _mock_response(MOCK_GEO_FOUND)
        result = geocode("São Paulo")
        self.assertEqual(result["timezone"], "America/Sao_Paulo")

    @patch("weather.requests.get")
    def test_city_not_found_returns_none(self, mock_get):
        mock_get.return_value = _mock_response(MOCK_GEO_NOT_FOUND)
        result = geocode("CidadeQueNaoExiste")
        self.assertIsNone(result)

    @patch("weather.requests.get")
    def test_empty_results_list_returns_none(self, mock_get):
        mock_get.return_value = _mock_response({"results": []})
        result = geocode("XYZ")
        self.assertIsNone(result)

    @patch("weather.requests.get")
    def test_network_error_propagates(self, mock_get):
        mock_get.side_effect = requests.ConnectionError("no network")
        with self.assertRaises(requests.ConnectionError):
            geocode("São Paulo")

    @patch("weather.requests.get")
    def test_calls_geocoding_url(self, mock_get):
        mock_get.return_value = _mock_response(MOCK_GEO_FOUND)
        geocode("Recife")
        args, kwargs = mock_get.call_args
        self.assertEqual(args[0], weather.GEOCODING_URL)

    @patch("weather.requests.get")
    def test_passes_city_name_in_params(self, mock_get):
        mock_get.return_value = _mock_response(MOCK_GEO_FOUND)
        geocode("Manaus")
        _, kwargs = mock_get.call_args
        self.assertEqual(kwargs["params"]["name"], "Manaus")

    @patch("weather.requests.get")
    def test_requests_only_one_result(self, mock_get):
        mock_get.return_value = _mock_response(MOCK_GEO_FOUND)
        geocode("Fortaleza")
        _, kwargs = mock_get.call_args
        self.assertEqual(kwargs["params"]["count"], 1)


# ---------------------------------------------------------------------------
# get_weather
# ---------------------------------------------------------------------------

class TestGetWeather(unittest.TestCase):

    def _setup_mock(self, mock_get, geo=MOCK_GEO_FOUND, forecast=MOCK_FORECAST):
        mock_get.side_effect = [
            _mock_response(geo),
            _mock_response(forecast),
        ]

    @patch("weather.requests.get")
    def test_returns_dict_on_success(self, mock_get):
        self._setup_mock(mock_get)
        result = get_weather("São Paulo")
        self.assertIsInstance(result, dict)

    @patch("weather.requests.get")
    def test_top_level_keys_present(self, mock_get):
        self._setup_mock(mock_get)
        result = get_weather("São Paulo")
        self.assertIn("city", result)
        self.assertIn("country", result)
        self.assertIn("current", result)
        self.assertIn("forecast", result)

    @patch("weather.requests.get")
    def test_city_and_country_values(self, mock_get):
        self._setup_mock(mock_get)
        result = get_weather("São Paulo")
        self.assertEqual(result["city"], "São Paulo")
        self.assertEqual(result["country"], "Brasil")

    @patch("weather.requests.get")
    def test_current_has_all_required_keys(self, mock_get):
        self._setup_mock(mock_get)
        current = get_weather("São Paulo")["current"]
        required_keys = {
            "temperature", "feels_like", "humidity", "wind_speed",
            "precipitation", "weather_code", "is_day", "description",
            "icon_slug", "sunrise", "sunset",
        }
        for key in required_keys:
            with self.subTest(key=key):
                self.assertIn(key, current)

    @patch("weather.requests.get")
    def test_current_temperature_correct(self, mock_get):
        self._setup_mock(mock_get)
        current = get_weather("São Paulo")["current"]
        self.assertEqual(current["temperature"], 24.5)

    @patch("weather.requests.get")
    def test_current_sunrise_parsed(self, mock_get):
        self._setup_mock(mock_get)
        self.assertEqual(get_weather("São Paulo")["current"]["sunrise"], "06:15")

    @patch("weather.requests.get")
    def test_current_sunset_parsed(self, mock_get):
        self._setup_mock(mock_get)
        self.assertEqual(get_weather("São Paulo")["current"]["sunset"], "17:48")

    @patch("weather.requests.get")
    def test_current_is_day_flag(self, mock_get):
        self._setup_mock(mock_get)
        self.assertEqual(get_weather("São Paulo")["current"]["is_day"], 1)

    @patch("weather.requests.get")
    def test_forecast_has_exactly_5_days(self, mock_get):
        self._setup_mock(mock_get)
        self.assertEqual(len(get_weather("São Paulo")["forecast"]), 5)

    @patch("weather.requests.get")
    def test_forecast_items_have_all_required_keys(self, mock_get):
        self._setup_mock(mock_get)
        required_keys = {
            "date", "weekday", "temp_max", "temp_min", "precipitation",
            "wind_max", "weather_code", "description", "icon_slug",
            "sunrise", "sunset",
        }
        for day in get_weather("São Paulo")["forecast"]:
            with self.subTest(date=day["date"]):
                for key in required_keys:
                    self.assertIn(key, day)

    @patch("weather.requests.get")
    def test_forecast_weekdays_are_valid(self, mock_get):
        self._setup_mock(mock_get)
        valid = set(WEEKDAYS.values())
        for day in get_weather("São Paulo")["forecast"]:
            self.assertIn(day["weekday"], valid)

    @patch("weather.requests.get")
    def test_forecast_icon_slug_non_empty(self, mock_get):
        self._setup_mock(mock_get)
        for day in get_weather("São Paulo")["forecast"]:
            self.assertGreater(len(day["icon_slug"]), 0)

    @patch("weather.requests.get")
    def test_forecast_excludes_today(self, mock_get):
        """Forecast should start from index 1 (tomorrow), not index 0 (today)."""
        self._setup_mock(mock_get)
        result = get_weather("São Paulo")
        # daily["time"][0] is today, forecast[0]["date"] must be daily["time"][1]
        self.assertEqual(result["forecast"][0]["date"], "2026-07-04")

    @patch("weather.requests.get")
    def test_precipitation_none_treated_as_zero(self, mock_get):
        """None values in precipitation_sum must not raise an error."""
        forecast = {
            **MOCK_FORECAST,
            "daily": {
                **MOCK_FORECAST["daily"],
                "precipitation_sum": [0.0, None, None, 0.0, 0.1, 12.0],
            },
        }
        mock_get.side_effect = [
            _mock_response(MOCK_GEO_FOUND),
            _mock_response(forecast),
        ]
        result = get_weather("São Paulo")
        self.assertEqual(result["forecast"][0]["precipitation"], 0.0)
        self.assertEqual(result["forecast"][1]["precipitation"], 0.0)

    @patch("weather.requests.get")
    def test_night_weather_code_selects_night_slug(self, mock_get):
        night_forecast = {
            **MOCK_FORECAST,
            "current": {**MOCK_FORECAST["current"], "weather_code": 0, "is_day": 0},
        }
        mock_get.side_effect = [
            _mock_response(MOCK_GEO_FOUND),
            _mock_response(night_forecast),
        ]
        result = get_weather("São Paulo")
        self.assertEqual(result["current"]["icon_slug"], "clear-night")
        self.assertEqual(result["current"]["is_day"], 0)

    @patch("weather.requests.get")
    def test_city_not_found_returns_none(self, mock_get):
        mock_get.return_value = _mock_response(MOCK_GEO_NOT_FOUND)
        self.assertIsNone(get_weather("CidadeInexistente"))

    @patch("weather.requests.get")
    def test_network_error_propagates(self, mock_get):
        mock_get.side_effect = requests.ConnectionError("timeout")
        with self.assertRaises(requests.ConnectionError):
            get_weather("São Paulo")

    @patch("weather.requests.get")
    def test_calls_forecast_url_after_geocode(self, mock_get):
        self._setup_mock(mock_get)
        get_weather("São Paulo")
        self.assertEqual(mock_get.call_count, 2)
        second_call_url = mock_get.call_args_list[1][0][0]
        self.assertEqual(second_call_url, weather.FORECAST_URL)

    @patch("weather.requests.get")
    def test_forecast_uses_coordinates_from_geocode(self, mock_get):
        self._setup_mock(mock_get)
        get_weather("São Paulo")
        _, kwargs = mock_get.call_args_list[1]
        self.assertAlmostEqual(kwargs["params"]["latitude"], -23.5505, places=3)
        self.assertAlmostEqual(kwargs["params"]["longitude"], -46.6333, places=3)

    @patch("weather.requests.get")
    def test_forecast_requests_6_days(self, mock_get):
        self._setup_mock(mock_get)
        get_weather("São Paulo")
        _, kwargs = mock_get.call_args_list[1]
        self.assertEqual(kwargs["params"]["forecast_days"], 6)

    @patch("weather.requests.get")
    def test_wind_speed_unit_is_kmh(self, mock_get):
        self._setup_mock(mock_get)
        get_weather("São Paulo")
        _, kwargs = mock_get.call_args_list[1]
        self.assertEqual(kwargs["params"]["wind_speed_unit"], "kmh")


if __name__ == "__main__":
    unittest.main()
