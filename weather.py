import requests
from datetime import datetime

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WEEKDAYS = {
    0: "Segunda",
    1: "Terça",
    2: "Quarta",
    3: "Quinta",
    4: "Sexta",
    5: "Sábado",
    6: "Domingo",
}

# WMO Weather Interpretation Codes mapped to description and Meteocons slugs
WMO_MAP = {
    0:  {"description": "Céu limpo",              "day": "clear-day",               "night": "clear-night"},
    1:  {"description": "Principalmente limpo",    "day": "partly-cloudy-day",       "night": "partly-cloudy-night"},
    2:  {"description": "Parcialmente nublado",    "day": "partly-cloudy-day",       "night": "partly-cloudy-night"},
    3:  {"description": "Nublado",                 "day": "overcast",                "night": "overcast"},
    45: {"description": "Névoa",                   "day": "fog-day",                 "night": "fog-night"},
    48: {"description": "Neblina com geada",       "day": "fog-day",                 "night": "fog-night"},
    51: {"description": "Garoa leve",              "day": "drizzle",                 "night": "drizzle"},
    53: {"description": "Garoa moderada",          "day": "drizzle",                 "night": "drizzle"},
    55: {"description": "Garoa intensa",           "day": "drizzle",                 "night": "drizzle"},
    57: {"description": "Garoa congelante leve",   "day": "drizzle",                 "night": "drizzle"},
    58: {"description": "Garoa congelante intensa","day": "drizzle",                 "night": "drizzle"},
    61: {"description": "Chuva leve",              "day": "rain",                    "night": "rain"},
    63: {"description": "Chuva moderada",          "day": "rain",                    "night": "rain"},
    65: {"description": "Chuva intensa",           "day": "rain",                    "night": "rain"},
    66: {"description": "Chuva congelante leve",   "day": "rain",                    "night": "rain"},
    67: {"description": "Chuva congelante intensa","day": "rain",                    "night": "rain"},
    71: {"description": "Neve leve",               "day": "snow",                    "night": "snow"},
    73: {"description": "Neve moderada",           "day": "snow",                    "night": "snow"},
    75: {"description": "Neve intensa",            "day": "snow",                    "night": "snow"},
    77: {"description": "Grãos de neve",           "day": "snow",                    "night": "snow"},
    80: {"description": "Pancadas de chuva",       "day": "partly-cloudy-day-rain",   "night": "partly-cloudy-night-rain"},
    81: {"description": "Pancadas de chuva",       "day": "partly-cloudy-day-rain",   "night": "partly-cloudy-night-rain"},
    82: {"description": "Pancadas fortes de chuva","day": "partly-cloudy-day-rain",   "night": "partly-cloudy-night-rain"},
    85: {"description": "Pancadas de neve",        "day": "partly-cloudy-day-snow",   "night": "partly-cloudy-night-snow"},
    86: {"description": "Pancadas fortes de neve", "day": "partly-cloudy-day-snow",   "night": "partly-cloudy-night-snow"},
    95: {"description": "Trovoada",                "day": "thunderstorms-day",       "night": "thunderstorms-night"},
    96: {"description": "Trovoada com granizo",    "day": "thunderstorms-day-rain",  "night": "thunderstorms-night-rain"},
    99: {"description": "Trovoada com granizo",    "day": "thunderstorms-day-rain",  "night": "thunderstorms-night-rain"},
}

_FALLBACK = {"description": "Tempo variável", "day": "partly-cloudy-day", "night": "partly-cloudy-night"}


def _resolve_wmo(code: int, is_day: bool = True) -> tuple[str, str]:
    info = WMO_MAP.get(code, _FALLBACK)
    slug = info["day"] if is_day else info["night"]
    return info["description"], slug


def _parse_time(iso_str: str) -> str:
    """Extract HH:MM from an ISO datetime string like '2026-07-04T06:45'."""
    if "T" in iso_str:
        return iso_str.split("T")[1][:5]
    return iso_str


def geocode(city: str) -> dict | None:
    resp = requests.get(
        GEOCODING_URL,
        params={"name": city, "count": 1, "language": "pt", "format": "json"},
        timeout=10,
    )
    resp.raise_for_status()
    results = resp.json().get("results")
    if not results:
        return None
    r = results[0]
    return {
        "name": r["name"],
        "country": r.get("country", ""),
        "latitude": r["latitude"],
        "longitude": r["longitude"],
        "timezone": r.get("timezone", "auto"),
    }


def get_weather(city: str) -> dict | None:
    location = geocode(city)
    if location is None:
        return None

    resp = requests.get(
        FORECAST_URL,
        params={
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "current": (
                "temperature_2m,relative_humidity_2m,apparent_temperature,"
                "weather_code,wind_speed_10m,precipitation,is_day"
            ),
            "daily": (
                "weather_code,temperature_2m_max,temperature_2m_min,"
                "precipitation_sum,wind_speed_10m_max,sunrise,sunset"
            ),
            "timezone": location["timezone"],
            "forecast_days": 6,
            "wind_speed_unit": "kmh",
        },
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()

    cur = data["current"]
    daily = data["daily"]

    is_day = bool(cur.get("is_day", 1))
    description, icon_slug = _resolve_wmo(cur["weather_code"], is_day)

    current = {
        "temperature": round(cur["temperature_2m"], 1),
        "feels_like": round(cur["apparent_temperature"], 1),
        "humidity": cur["relative_humidity_2m"],
        "wind_speed": round(cur["wind_speed_10m"], 1),
        "precipitation": round(cur["precipitation"], 1),
        "weather_code": cur["weather_code"],
        "is_day": 1 if is_day else 0,
        "description": description,
        "icon_slug": icon_slug,
        "sunrise": _parse_time(daily["sunrise"][0]),
        "sunset": _parse_time(daily["sunset"][0]),
    }

    forecast = []
    for i in range(1, 6):
        date_str = daily["time"][i]
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        day_code = daily["weather_code"][i]
        day_desc, day_slug = _resolve_wmo(day_code, is_day=True)

        forecast.append({
            "date": date_str,
            "weekday": WEEKDAYS[dt.weekday()],
            "temp_max": round(daily["temperature_2m_max"][i], 1),
            "temp_min": round(daily["temperature_2m_min"][i], 1),
            "precipitation": round(daily["precipitation_sum"][i] or 0, 1),
            "wind_max": round(daily["wind_speed_10m_max"][i], 1),
            "weather_code": day_code,
            "description": day_desc,
            "icon_slug": day_slug,
            "sunrise": _parse_time(daily["sunrise"][i]),
            "sunset": _parse_time(daily["sunset"][i]),
        })

    return {
        "city": location["name"],
        "country": location["country"],
        "current": current,
        "forecast": forecast,
    }
