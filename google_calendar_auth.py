"""
Run this script once to complete the Google OAuth2 flow and generate token.json.
After this, the MCP server will use the saved token automatically.

Usage:
    python google_calendar_auth.py
"""

import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/calendar"]

SCRIPT_DIR = Path(__file__).resolve().parent
CREDENTIALS_FILE = os.environ.get(
    "GOOGLE_CREDENTIALS_FILE", str(SCRIPT_DIR / "credentials.json")
)
TOKEN_FILE = os.environ.get("GOOGLE_TOKEN_FILE", str(SCRIPT_DIR / "token.json"))


def authenticate():
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_FILE):
                print(f"ERROR: {CREDENTIALS_FILE} not found.")
                print("Download it from Google Cloud Console > APIs & Services > Credentials.")
                return

            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())
        print(f"Token saved to {TOKEN_FILE}")

    service = build("calendar", "v3", credentials=creds)
    calendars = service.calendarList().list().execute()
    print(f"\nAuthentication successful! Found {len(calendars.get('items', []))} calendar(s):")
    for cal in calendars.get("items", []):
        print(f"  - {cal['summary']} ({cal['id']})")


if __name__ == "__main__":
    authenticate()
