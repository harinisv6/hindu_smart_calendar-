"""
===========================================================
UTILS MODULE
Shared helper functions used across the app:
- format_time: pretty-print a datetime as 12-hour time
- current_event: find which event window "now" falls in
- next_event: find the next upcoming event
- clear_screen: clear the terminal (cross-platform)
===========================================================
"""

from datetime import datetime, timedelta
import os
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def _to_ist(dt: datetime) -> datetime:
  """Normalize naive or timezone-aware datetime to IST."""
  if dt.tzinfo is None:
    return dt.replace(tzinfo=IST)
  return dt.astimezone(IST)


def format_time(dt):
  """
    Formats a datetime as e.g. '05:42:10 AM'.
    """
  return _to_ist(dt).strftime("%I:%M:%S %p")


def current_event(now, events):
  """
    Returns the event dict whose start/end window contains
    'now'. If none match, returns a placeholder "Normal Time"
    event ending at the next event's start.
    """
  now_ist = _to_ist(now)

  for event in events:
    start_ist = _to_ist(event["start"])
    end_ist = _to_ist(event["end"])
    if start_ist <= now_ist <= end_ist:
      remaining = end_ist - now_ist
      event_copy = dict(event)
      event_copy["start"] = start_ist
      event_copy["end"] = end_ist
      event_copy["remaining"] = _format_timedelta(remaining)
      return event_copy

  # Not inside any special period right now
  upcoming = next_event(now_ist, events)
  upcoming_start_ist = _to_ist(upcoming["start"])
  remaining = upcoming_start_ist - now_ist

  return {
      "name": "Normal Time",
      "start": now_ist,
      "end": upcoming_start_ist,
      "remaining": _format_timedelta(remaining),
  }


def next_event(now, events):
  """
    Returns the next event (by start time) that hasn't
    started yet. If all events for today have passed,
    returns the earliest event (assumed to repeat tomorrow).
    """
  now_ist = _to_ist(now)
  future_events = [e for e in events if _to_ist(e["start"]) > now_ist]

  if future_events:
    return min(future_events, key=lambda e: _to_ist(e["start"]))

  # Everything today has passed; just show the earliest one
  return min(events, key=lambda e: _to_ist(e["start"]))


def _format_timedelta(td):
  """
    Formats a timedelta as 'Hh Mm Ss', hiding zero components.
    """
  total_seconds = int(td.total_seconds())
  if total_seconds < 0:
    total_seconds = 0

  hours, remainder = divmod(total_seconds, 3600)
  minutes, seconds = divmod(remainder, 60)

  parts = []
  if hours:
    parts.append(f"{hours}h")
  if minutes:
    parts.append(f"{minutes}m")
  parts.append(f"{seconds}s")

  return " ".join(parts)


def clear_screen():
  """
    Clears the terminal on both Windows and Unix-like systems.
    """
  os.system("cls" if os.name == "nt" else "clear")
