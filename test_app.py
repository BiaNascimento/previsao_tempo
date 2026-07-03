"""
Integration tests for app.py
Uses Flask's test client; weather.get_weather is mocked to avoid real HTTP calls.
"""

import unittest
from unittest.mock import patch

import requests as req

from app import app

# ---------------------------------------------------------------------------
# Shared mock payload — mimics a successful get_weather() return value
# ---------------------------------------------------------------------------

_FORECAST_DAYS = [
    {
        "date": f"2026-07-0{i + 4}",
        "weekday": ["Sábado", "Domingo", "Segunda", "Terça", "Quarta"][i],
        "temp_max": 28.0,
        "temp_min": 18.0,
        "precipitation": 0.0,
        "wind_max": 15.0,
        "weather_code": 2,
        "description": "Parcialmente nublado",
        "icon_slug": "partly-cloudy-day",
        "sunrise": "06:16",
        "sunset": "17:49",
    }
    for i in range(5)
]

MOCK_WEATHER_DATA = {
    "city": "São Paulo",
    "country": "Brasil",
    "current": {
        "temperature": 24.5,
        "feels_like": 26.1,
        "humidity": 68,
        "wind_speed": 12.3,
        "precipitation": 0.0,
        "weather_code": 2,
        "is_day": 1,
        "description": "Parcialmente nublado",
        "icon_slug": "partly-cloudy-day",
        "sunrise": "06:15",
        "sunset": "17:48",
    },
    "forecast": _FORECAST_DAYS,
}


class TestIndex(unittest.TestCase):
    """Tests for the HTML page served at GET /"""

    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_returns_200(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)

    def test_content_type_is_html(self):
        resp = self.client.get("/")
        self.assertIn("text/html", resp.content_type)

    def test_contains_search_form(self):
        resp = self.client.get("/")
        self.assertIn(b"search-form", resp.data)

    def test_contains_city_input(self):
        resp = self.client.get("/")
        self.assertIn(b"city-input", resp.data)

    def test_contains_search_button(self):
        resp = self.client.get("/")
        self.assertIn(b"search-btn", resp.data)

    def test_references_meteocons(self):
        resp = self.client.get("/")
        self.assertIn(b"meteocons", resp.data)

    def test_references_open_meteo(self):
        resp = self.client.get("/")
        self.assertIn(b"open-meteo", resp.data.lower())

    def test_static_css_referenced(self):
        resp = self.client.get("/")
        self.assertIn(b"style.css", resp.data)

    def test_static_js_referenced(self):
        resp = self.client.get("/")
        self.assertIn(b"app.js", resp.data)


class TestWeatherEndpointSuccess(unittest.TestCase):
    """Tests for successful responses from GET /api/weather"""

    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_returns_200(self, _):
        resp = self.client.get("/api/weather?city=S%C3%A3o+Paulo")
        self.assertEqual(resp.status_code, 200)

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_content_type_is_json(self, _):
        resp = self.client.get("/api/weather?city=S%C3%A3o+Paulo")
        self.assertIn("application/json", resp.content_type)

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_response_has_city_key(self, _):
        resp = self.client.get("/api/weather?city=S%C3%A3o+Paulo")
        self.assertIn("city", resp.get_json())

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_response_city_value(self, _):
        resp = self.client.get("/api/weather?city=S%C3%A3o+Paulo")
        self.assertEqual(resp.get_json()["city"], "São Paulo")

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_response_has_country_key(self, _):
        resp = self.client.get("/api/weather?city=S%C3%A3o+Paulo")
        self.assertIn("country", resp.get_json())

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_response_has_current_block(self, _):
        resp = self.client.get("/api/weather?city=S%C3%A3o+Paulo")
        self.assertIn("current", resp.get_json())

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_current_has_temperature(self, _):
        current = self.client.get("/api/weather?city=S%C3%A3o+Paulo").get_json()["current"]
        self.assertIn("temperature", current)

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_current_has_icon_slug(self, _):
        current = self.client.get("/api/weather?city=S%C3%A3o+Paulo").get_json()["current"]
        self.assertIn("icon_slug", current)
        self.assertGreater(len(current["icon_slug"]), 0)

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_current_has_description(self, _):
        current = self.client.get("/api/weather?city=S%C3%A3o+Paulo").get_json()["current"]
        self.assertIn("description", current)

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_current_has_sunrise_and_sunset(self, _):
        current = self.client.get("/api/weather?city=S%C3%A3o+Paulo").get_json()["current"]
        self.assertIn("sunrise", current)
        self.assertIn("sunset", current)

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_response_has_forecast_key(self, _):
        resp = self.client.get("/api/weather?city=S%C3%A3o+Paulo")
        self.assertIn("forecast", resp.get_json())

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_forecast_has_5_days(self, _):
        forecast = self.client.get("/api/weather?city=S%C3%A3o+Paulo").get_json()["forecast"]
        self.assertEqual(len(forecast), 5)

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_forecast_day_has_weekday(self, _):
        day = self.client.get("/api/weather?city=S%C3%A3o+Paulo").get_json()["forecast"][0]
        self.assertIn("weekday", day)

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_forecast_day_has_temp_max_and_min(self, _):
        day = self.client.get("/api/weather?city=S%C3%A3o+Paulo").get_json()["forecast"][0]
        self.assertIn("temp_max", day)
        self.assertIn("temp_min", day)

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_city_param_passed_to_get_weather(self, mock_gw):
        self.client.get("/api/weather?city=Fortaleza")
        mock_gw.assert_called_once_with("Fortaleza")

    @patch("app.get_weather", return_value=MOCK_WEATHER_DATA)
    def test_city_param_stripped_of_whitespace(self, mock_gw):
        self.client.get("/api/weather?city=+Bel%C3%A9m+")
        mock_gw.assert_called_once_with("Belém")


class TestWeatherEndpointErrors(unittest.TestCase):
    """Tests for error conditions in GET /api/weather"""

    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_missing_city_param_returns_400(self):
        resp = self.client.get("/api/weather")
        self.assertEqual(resp.status_code, 400)

    def test_missing_city_has_error_key(self):
        resp = self.client.get("/api/weather")
        self.assertIn("error", resp.get_json())

    def test_empty_city_returns_400(self):
        resp = self.client.get("/api/weather?city=")
        self.assertEqual(resp.status_code, 400)

    def test_whitespace_only_city_returns_400(self):
        resp = self.client.get("/api/weather?city=+++")
        self.assertEqual(resp.status_code, 400)

    @patch("app.get_weather", return_value=None)
    def test_unknown_city_returns_404(self, _):
        resp = self.client.get("/api/weather?city=CidadeQueNaoExiste")
        self.assertEqual(resp.status_code, 404)

    @patch("app.get_weather", return_value=None)
    def test_unknown_city_has_error_key(self, _):
        resp = self.client.get("/api/weather?city=CidadeQueNaoExiste")
        self.assertIn("error", resp.get_json())

    @patch("app.get_weather")
    def test_request_exception_returns_502(self, mock_gw):
        mock_gw.side_effect = req.RequestException("connection timeout")
        resp = self.client.get("/api/weather?city=S%C3%A3o+Paulo")
        self.assertEqual(resp.status_code, 502)

    @patch("app.get_weather")
    def test_request_exception_has_error_key(self, mock_gw):
        mock_gw.side_effect = req.RequestException("connection timeout")
        resp = self.client.get("/api/weather?city=S%C3%A3o+Paulo")
        self.assertIn("error", resp.get_json())

    @patch("app.get_weather")
    def test_http_error_returns_502(self, mock_gw):
        mock_gw.side_effect = req.HTTPError("503 upstream")
        resp = self.client.get("/api/weather?city=Recife")
        self.assertEqual(resp.status_code, 502)

    def test_unknown_route_returns_404(self):
        resp = self.client.get("/rota-que-nao-existe")
        self.assertEqual(resp.status_code, 404)

    def test_post_to_api_weather_not_allowed(self):
        resp = self.client.post("/api/weather?city=Recife")
        self.assertIn(resp.status_code, [404, 405])


if __name__ == "__main__":
    unittest.main()
