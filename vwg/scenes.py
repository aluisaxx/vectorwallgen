"""Scenes that follow the time of day, the season and (optionally) the weather.

``pick_scene()`` chooses an engine, palette and mood for "right now":

* the weather picks the subject: rain -> erosion/ripples/fluid, snow or frost -> crystals,
  thunderstorms -> lightning, fog -> soft flow fields, strong wind -> fluid/vortex, a clear
  night -> galaxies and star charts, a clear day -> something of the season;
* the time of day picks the palette (SOL -> MIDSOL -> MIDLUNA -> LUNA, as the daily timer always
  did), and sunrise/sunset add a golden or rose mood.

Weather is optional and only used when the user gives a location (``--weather LAT,LON``). It is
read from Open-Meteo (free, no account or key), which receives only those coordinates, and cached
for 30 minutes. Without a location, or offline, scenes follow the time and the season alone.

The choice is seeded by the date and hour, so re-running within the same hour gives the same
scene.
"""

import datetime
import json
import os
import random
import time
import urllib.request

_CACHE = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "vectorwallgen",
                      "weather.json")
_TTL = 30 * 60

# WMO weather interpretation codes (Open-Meteo)
_RAIN = set(range(51, 68)) | {80, 81, 82}
_SNOW = set(range(71, 78)) | {85, 86}
_STORM = {95, 96, 99}
_FOG = {45, 48}

SCENES = {
    "rain":   {"engines": ("erosion", "ripple", "fluid", "caustics"), "palettes": ("nordic", "blueprint", "arctic", "midluna"),
               "moods": ("deep-sea", "nocturne", "neutral")},
    "snow":   {"engines": ("crystal", "crystal", "dla", "voronoi"), "palettes": ("arctic", "luna", "midluna", "nordic"),
               "moods": ("neutral", "nocturne")},
    "storm":  {"engines": ("lightning", "magnetic", "plasma", "vortex"), "palettes": ("eclipse", "luna", "cyberpunk"),
               "moods": ("cyber-bloom", "nocturne")},
    "fog":    {"engines": ("flowfield", "dunes", "ridge", "aurora"), "palettes": ("sumie", "parchment", "monochrome", "noir"),
               "moods": ("neutral",)},
    "wind":   {"engines": ("fluid", "vortex", "flowfield", "boids"), "palettes": ("nordic", "parchment", "luna", "midluna"),
               "moods": ("neutral", "aurora")},
    "night":  {"engines": ("galaxy", "astro", "orbital", "aurora", "lensing"), "palettes": ("luna", "eclipse", "noir"),
               "moods": ("nocturne", "aurora", "neutral")},
    "spring": {"engines": ("phyllotaxis", "lsystem", "canopy", "growth", "circle_pack"), "palettes": ("sakura", "sol", "emerald", "biolume"),
               "moods": ("neutral", "golden")},
    "summer": {"engines": ("dunes", "caustics", "ripple", "reaction"), "palettes": ("sol", "midsol", "solarized", "lavender"),
               "moods": ("neutral", "golden", "teal-orange")},
    "autumn": {"engines": ("mycelium", "physarum", "ants", "erosion"), "palettes": ("terracotta", "amber", "midsol"),
               "moods": ("golden", "ember", "neutral")},
    "winter": {"engines": ("crystal", "magnetic", "field_lines", "voronoi"), "palettes": ("arctic", "nordic", "luna", "midluna"),
               "moods": ("neutral", "nocturne")},
}


def parse_location(text):
    """'52.23, 21.01' -> (52.23, 21.01); None when empty or invalid."""
    try:
        lat, lon = (float(v) for v in str(text).replace(";", ",").split(",")[:2])
    except (ValueError, TypeError):
        return None
    if -90 <= lat <= 90 and -180 <= lon <= 180:
        return round(lat, 2), round(lon, 2)   # ~1 km is plenty for weather; sends no more than that
    return None


def fetch_weather(location, timeout=6.0):
    """Current weather for (lat, lon) from Open-Meteo, cached. Returns a dict or None (offline, error)."""
    if not location:
        return None
    lat, lon = location
    try:
        with open(_CACHE, "r", encoding="utf-8") as fh:
            cached = json.load(fh)
        if cached.get("loc") == [lat, lon] and time.time() - cached.get("t", 0) < _TTL:
            return cached["w"]
    except (OSError, ValueError, KeyError):
        pass
    url = ("https://api.open-meteo.com/v1/forecast"
           f"?latitude={lat}&longitude={lon}"
           "&current=temperature_2m,weather_code,wind_speed_10m,cloud_cover,is_day"
           "&daily=sunrise,sunset&timezone=auto&forecast_days=1")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "VectorWallGen"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
        cur = data["current"]
        w = {"code": int(cur.get("weather_code", 0)), "temp": float(cur.get("temperature_2m", 10.0)),
             "wind": float(cur.get("wind_speed_10m", 0.0)), "cloud": float(cur.get("cloud_cover", 0.0)),
             "is_day": bool(cur.get("is_day", 1)),
             "sunrise": (data.get("daily", {}).get("sunrise") or [None])[0],
             "sunset": (data.get("daily", {}).get("sunset") or [None])[0]}
    except Exception:
        return None
    try:
        os.makedirs(os.path.dirname(_CACHE), exist_ok=True)
        with open(_CACHE, "w", encoding="utf-8") as fh:
            json.dump({"t": time.time(), "loc": [lat, lon], "w": w}, fh)
    except OSError:
        pass
    return w


def _season(now, lat=None):
    m = now.month
    s = ("winter", "winter", "spring", "spring", "spring", "summer", "summer", "summer", "autumn", "autumn",
         "autumn", "winter")[m - 1]
    if lat is not None and lat < 0:   # southern hemisphere
        s = {"winter": "summer", "summer": "winter", "spring": "autumn", "autumn": "spring"}[s]
    return s


def _hours(iso):
    try:
        t = datetime.datetime.fromisoformat(iso)
        return t.hour + t.minute / 60.0
    except (TypeError, ValueError):
        return None


def _sun_times(now, lat):
    """Approximate local sunrise/sunset hours from latitude and date (no network needed)."""
    import math
    n = now.timetuple().tm_yday
    decl = math.radians(23.44) * math.sin(2 * math.pi * (284 + n) / 365.0)
    phi = math.radians(45.0 if lat is None else lat)
    x = max(-1.0, min(1.0, -math.tan(phi) * math.tan(decl)))
    half = math.degrees(math.acos(x)) / 15.0
    noon = 12.25 + (1.0 if time.localtime(time.mktime(now.timetuple())).tm_isdst > 0 else 0.0)
    return noon - half, noon + half


def time_palette(hour):
    """The daily timer's light curve: SOL by day, MIDSOL late afternoon, MIDLUNA evening/dawn, LUNA at night."""
    if 9 <= hour < 16:
        return "sol"
    if 16 <= hour < 20:
        return "midsol"
    if 20 <= hour < 23 or 5 <= hour < 9:
        return "midluna"
    return "luna"


def pick_scene(now=None, weather=None, location=None, available=None):
    """Return {"engine", "palette", "mood", "reason"} for ``now`` (a datetime) and optional ``weather``."""
    now = now or datetime.datetime.now()
    rng = random.Random(now.strftime("%Y%m%d%H"))
    hour = now.hour + now.minute / 60.0
    lat = location[0] if location else None
    rise = _hours(weather.get("sunrise")) if weather else None
    sset = _hours(weather.get("sunset")) if weather else None
    if rise is None or sset is None:
        rise, sset = _sun_times(now, lat)
    is_night = (not weather["is_day"]) if weather else (hour < rise or hour >= sset)

    kind, why = None, ""
    if weather:
        code = weather["code"]
        if code in _STORM:
            kind, why = "storm", "thunderstorm"
        elif code in _SNOW:
            kind, why = "snow", "snow"
        elif code in _RAIN:
            kind, why = "rain", "rain"
        elif code in _FOG:
            kind, why = "fog", "fog"
        elif weather["wind"] >= 35:
            kind, why = "wind", f"wind {weather['wind']:.0f} km/h"
        elif weather["temp"] <= -3:
            kind, why = "snow", f"frost {weather['temp']:.0f} °C"
    if kind is None:
        if is_night:
            kind, why = "night", "clear night" if weather else "night"
        else:
            kind = _season(now, lat)
            why = kind if not weather else f"{kind}, {'cloudy' if weather['cloud'] > 70 else 'clear'}"
    spec = SCENES[kind]
    engines = [e for e in spec["engines"] if available is None or e in available] or ["map"]
    engine = rng.choice(engines)

    # palette: the scene's own on a matching side of the day, else the time-of-day curve
    base = time_palette(now.hour)
    dark_now = base in ("midluna", "luna")
    from .palettes import build_unified_palettes
    from .themepair import is_dark_palette
    themes = build_unified_palettes()
    own = [p for p in spec["palettes"] if p in themes and is_dark_palette(themes[p]) == dark_now]
    palette = rng.choice(own) if own and rng.random() < 0.6 else base

    mood = rng.choice(spec["moods"])
    if abs(hour - rise) < 1.0:
        mood, why = "rose-dusk", why + ", sunrise"
    elif abs(hour - sset) < 1.0:
        mood, why = "golden", why + ", sunset"
    return {"engine": engine, "palette": palette, "mood": mood, "reason": why, "kind": kind,
            "night": bool(is_night), "hour": hour, "sunrise": rise, "sunset": sset}
