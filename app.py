from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse

from brahma import get_brahma_muhurta
from gulikai import get_gulikai
from location import get_location
from nalla import get_nalla_neram
from rahu import get_rahu_kalam
from sunrise import get_sun_times
from utils import current_event, format_time, next_event
from yamakanda import get_yamaganda

# =========================================================
# HINDU SMART CLOCK - FASTAPI
# =========================================================

app = FastAPI(
    title="Hindu Smart Clock",
    description="Hindu auspicious and inauspicious timing API",
    version="2.0",
)

BASE_DIR = Path(__file__).resolve().parent
IST = ZoneInfo("Asia/Kolkata")

# Cache daily values per date (YYYY-MM-DD)
_daily_cache: dict[str, object] = {
    "date_key": None,
    "location": None,
    "sunrise": None,
    "sunset": None,
}


def resolve_index_file() -> Path | None:
  """Check frontend/index.html first, then root index.html."""
  candidates = [
      BASE_DIR / "frontend" / "index.html",
      BASE_DIR / "index.html",
  ]
  for path in candidates:
    if path.is_file():
      return path
  return None


def get_daily_context(now: datetime) -> tuple[dict, object, object]:
  """Fetch and cache location, sunrise, and sunset for the current IST day."""
  date_key = now.strftime("%Y-%m-%d")
  if _daily_cache["date_key"] != date_key:
    loc = get_location()
    sunrise, sunset = get_sun_times(loc["latitude"], loc["longitude"])
    _daily_cache["date_key"] = date_key
    _daily_cache["location"] = loc
    _daily_cache["sunrise"] = sunrise
    _daily_cache["sunset"] = sunset

  return (
      _daily_cache["location"],
      _daily_cache["sunrise"],
      _daily_cache["sunset"],
  )


def build_events(now: datetime, sunrise, sunset) -> list[dict]:
  """Build all timing events for the current moment."""
  return [
      get_brahma_muhurta(sunrise),
      get_nalla_neram(now, sunrise, sunset),
      get_rahu_kalam(now, sunrise, sunset),
      get_yamaganda(now, sunrise, sunset),
      get_gulikai(now, sunrise, sunset),
  ]


# =========================================================
# HOME PAGE
# =========================================================


@app.get("/")
def home():
  index_file = resolve_index_file()
  if index_file is None:
    return JSONResponse(
        status_code=404,
        content={
            "error": "index.html not found",
            "checked": [
                str(BASE_DIR / "frontend" / "index.html"),
                str(BASE_DIR / "index.html"),
            ],
        },
    )
  return FileResponse(index_file)


# =========================================================
# CLOCK API
# =========================================================


@app.get("/clock")
def get_clock():
  now = datetime.now(IST)
  _, sunrise, sunset = get_daily_context(now)
  events = build_events(now, sunrise, sunset)

  current = current_event(now, events)
  upcoming = next_event(now, events)

  return {
      "time": now.strftime("%I:%M:%S %p"),
      "date": now.strftime("%A, %d %b %Y"),
      "current": (
          {"name": current["name"], "end": format_time(current["end"])}
          if current
          else None
      ),
      "next": (
          {"name": upcoming["name"], "start": format_time(upcoming["start"])}
          if upcoming
          else None
      ),
  }


# =========================================================
# TODAY'S SCHEDULE API
# =========================================================


@app.get("/schedule")
def get_schedule():
  now = datetime.now(IST)
  _, sunrise, sunset = get_daily_context(now)
  events = build_events(now, sunrise, sunset)

  schedule = [
      {
          "name": event["name"],
          "start": format_time(event["start"]),
          "end": format_time(event["end"]),
      }
      for event in sorted(events, key=lambda x: x["start"])
  ]

  return {
      "date": now.strftime("%A, %d %b %Y"),
      "events": schedule,
  }


# =========================================================
# LOCATION API
# =========================================================


@app.get("/location")
def get_current_location():
  now = datetime.now(IST)
  loc, _, _ = get_daily_context(now)
  return {
      "latitude": loc["latitude"],
      "longitude": loc["longitude"],
  }


# =========================================================
# SUNRISE / SUNSET API
# =========================================================


@app.get("/sun")
def get_sunrise_sunset():
  now = datetime.now(IST)
  _, sunrise, sunset = get_daily_context(now)
  return {
      "sunrise": format_time(sunrise),
      "sunset": format_time(sunset),
  }
