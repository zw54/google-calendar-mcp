import os
import datetime
from pathlib import Path

from fastmcp import FastMCP
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ["https://www.googleapis.com/auth/calendar"]

SCRIPT_DIR = Path(__file__).resolve().parent
CREDENTIALS_FILE = os.environ.get(
    "GOOGLE_CREDENTIALS_FILE", str(SCRIPT_DIR / "credentials.json")
)
TOKEN_FILE = os.environ.get("GOOGLE_TOKEN_FILE", str(SCRIPT_DIR / "token.json"))

mcp = FastMCP("Google Calendar MCP Server")


def _get_calendar_service():
    """Authenticate and return a Google Calendar API service object."""
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    return build("calendar", "v3", credentials=creds)


@mcp.tool
def list_calendar_events(
    max_results: int = 10,
    time_min: str | None = None,
    time_max: str | None = None,
    calendar_id: str = "primary",
) -> list[dict]:
    """
    List upcoming events from a Google Calendar.

    - **max_results**: Maximum number of events to return (default 10).
    - **time_min**: Lower bound (inclusive) as an RFC3339 timestamp
      (e.g. "2026-03-15T00:00:00Z"). Defaults to now.
    - **time_max**: Upper bound (exclusive) as an RFC3339 timestamp.
      If omitted, no upper bound is applied.
    - **calendar_id**: Calendar to query. Defaults to "primary".

    :return: A list of event dicts with id, summary, start, end, location,
             description, and htmlLink.
    """
    service = _get_calendar_service()

    if time_min is None:
        time_min = datetime.datetime.now(tz=datetime.timezone.utc).isoformat()

    kwargs: dict = {
        "calendarId": calendar_id,
        "timeMin": time_min,
        "maxResults": max_results,
        "singleEvents": True,
        "orderBy": "startTime",
    }
    if time_max is not None:
        kwargs["timeMax"] = time_max

    try:
        result = service.events().list(**kwargs).execute()
    except HttpError as e:
        return [{"error": str(e)}]

    events = result.get("items", [])
    return [
        {
            "id": ev.get("id"),
            "summary": ev.get("summary", "(no title)"),
            "start": ev["start"].get("dateTime", ev["start"].get("date")),
            "end": ev["end"].get("dateTime", ev["end"].get("date")),
            "location": ev.get("location"),
            "description": ev.get("description"),
            "htmlLink": ev.get("htmlLink"),
        }
        for ev in events
    ]


@mcp.tool
def create_calendar_event(
    summary: str,
    start_datetime: str,
    end_datetime: str,
    description: str | None = None,
    location: str | None = None,
    timezone: str = "America/New_York",
    calendar_id: str = "primary",
) -> dict:
    """
    Create a new event on a Google Calendar.

    - **summary**: Title of the event.
    - **start_datetime**: Start time as an RFC3339 timestamp
      (e.g. "2026-03-20T10:00:00").
    - **end_datetime**: End time as an RFC3339 timestamp
      (e.g. "2026-03-20T11:00:00").
    - **description**: Optional event description / notes.
    - **location**: Optional location string.
    - **timezone**: IANA timezone for the event (default "America/New_York").
    - **calendar_id**: Calendar to create the event in. Defaults to "primary".

    :return: A dict with the created event's id, summary, start, end,
             and htmlLink.
    """
    service = _get_calendar_service()

    event_body: dict = {
        "summary": summary,
        "start": {
            "dateTime": start_datetime,
            "timeZone": timezone,
        },
        "end": {
            "dateTime": end_datetime,
            "timeZone": timezone,
        },
    }
    if description:
        event_body["description"] = description
    if location:
        event_body["location"] = location

    try:
        created = (
            service.events()
            .insert(calendarId=calendar_id, body=event_body)
            .execute()
        )
    except HttpError as e:
        return {"error": str(e)}

    return {
        "id": created.get("id"),
        "summary": created.get("summary"),
        "start": created["start"].get("dateTime", created["start"].get("date")),
        "end": created["end"].get("dateTime", created["end"].get("date")),
        "htmlLink": created.get("htmlLink"),
    }


if __name__ == "__main__":
    mcp.run()
