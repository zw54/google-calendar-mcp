# Google Calendar MCP Server

A [FastMCP](https://github.com/jlowin/fastmcp) server that exposes Google Calendar as tools for AI coding agents in Cursor and Claude Code. Agents can list upcoming events and create new ones on your behalf.

## Tools

| Tool | Description |
|------|-------------|
| `list_calendar_events` | Fetch upcoming events from any Google Calendar. Filter by time range, limit results, and target specific calendars. |
| `create_calendar_event` | Create a new calendar event with a title, start/end time, description, location, and timezone. |

### `list_calendar_events`

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `max_results` | `int` | `10` | Maximum number of events to return. |
| `time_min` | `string \| null` | now | Lower bound (inclusive), RFC3339 timestamp (e.g. `2026-03-15T00:00:00Z`). |
| `time_max` | `string \| null` | `null` | Upper bound (exclusive), RFC3339 timestamp. |
| `calendar_id` | `string` | `"primary"` | Calendar to query. |

**Returns:** A list of event objects with `id`, `summary`, `start`, `end`, `location`, `description`, and `htmlLink`.

### `create_calendar_event`

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `summary` | `string` | *(required)* | Title of the event. |
| `start_datetime` | `string` | *(required)* | Start time, RFC3339 (e.g. `2026-03-20T10:00:00`). |
| `end_datetime` | `string` | *(required)* | End time, RFC3339 (e.g. `2026-03-20T11:00:00`). |
| `description` | `string \| null` | `null` | Event description / notes. |
| `location` | `string \| null` | `null` | Location string. |
| `timezone` | `string` | `"America/New_York"` | IANA timezone (e.g. `America/Chicago`, `Europe/London`). |
| `calendar_id` | `string` | `"primary"` | Calendar to create the event in. |

**Returns:** An object with the created event's `id`, `summary`, `start`, `end`, and `htmlLink`.

---

## Prerequisites

- Python 3.10+
- A Google account with Google Calendar enabled
- A Google Cloud project with the Calendar API enabled

## Setup

### 1. Install dependencies

If using the project's Poetry config from the repo root:

```bash
poetry install --no-root
```

Or install directly with pip:

```bash
pip install fastmcp google-api-python-client google-auth-httplib2 google-auth-oauthlib
```

### 2. Create Google Cloud OAuth credentials

1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project or select an existing one.
3. Navigate to **APIs & Services > Library** and enable the **Google Calendar API**.
4. Go to **APIs & Services > Credentials** and click **Create Credentials > OAuth client ID**.
5. Choose **Desktop app** as the application type.
6. Download the resulting JSON file and save it as `credentials.json` inside the `google-calendar-mcp/` folder.

> **OAuth consent screen:** If prompted, set the user type to **External** (or **Internal** for Google Workspace orgs), add the scope `https://www.googleapis.com/auth/calendar`, and add your Google account as a test user.

### 3. Authenticate (one-time)

The MCP server runs as a background process, so it cannot open a browser on its own. Run the auth helper script once to complete the OAuth flow:

```bash
cd google-calendar-mcp
python google_calendar_auth.py
```

This will:
1. Open your browser for Google sign-in.
2. Ask you to grant calendar access.
3. Save a `token.json` file that the MCP server reuses automatically.

You should see output like:

```
Token saved to /path/to/google-calendar-mcp/token.json

Authentication successful! Found 1 calendar(s):
  - you@gmail.com (you@gmail.com)
```

> **Note:** If you see a "This app isn't verified" warning, click **Advanced** > **Go to \<app name\> (unsafe)**. This is expected for development OAuth apps that haven't gone through Google's verification process.

### 4. Register the MCP server

#### Cursor

Add an entry to your Cursor MCP config file. This is typically located at `~/.cursor/mcp.json` (or `%USERPROFILE%\.cursor\mcp.json` on Windows):

```json
{
  "mcpServers": {
    "google-calendar": {
      "command": "/path/to/python",
      "args": [
        "/absolute/path/to/google-calendar-mcp/google_calendar_mcp.py"
      ],
      "env": {
        "PYTHONUNBUFFERED": "1"
      }
    }
  }
}
```

Replace `/path/to/python` with your Python executable (run `python -c "import sys; print(sys.executable)"` to find it).

#### Claude Code

Add the server via the CLI:

```bash
claude mcp add google-calendar -- /path/to/python /absolute/path/to/google-calendar-mcp/google_calendar_mcp.py
```

### 5. Restart your IDE

After saving the config, restart Cursor (or Claude Code). The two tools will appear in your agent's tool list.

---

## Usage examples

Once registered, you can ask your agent things like:

- *"What's on my calendar this week?"*
- *"List my next 5 events."*
- *"Create a meeting called 'Sprint Review' on Friday at 2pm for one hour."*
- *"Schedule a dentist appointment on March 25th from 9am to 10am at 123 Main St."*

---

## Environment variables (optional)

| Variable | Default | Description |
|----------|---------|-------------|
| `GOOGLE_CREDENTIALS_FILE` | `./credentials.json` | Path to the OAuth client secrets file. |
| `GOOGLE_TOKEN_FILE` | `./token.json` | Path to the saved OAuth token file. |

These let you store credentials outside the project directory if preferred.

---

## File structure

```
google-calendar-mcp/
├── README.md                   # This file
├── google_calendar_mcp.py      # FastMCP server (the tool definitions)
├── google_calendar_auth.py     # One-time OAuth authentication helper
├── credentials.json            # Your Google OAuth client secrets (not committed)
└── token.json                  # Saved OAuth token (not committed, generated at auth time)
```

> **Security:** Never commit `credentials.json` or `token.json` to version control. Add them to your `.gitignore`.

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `credentials.json not found` | Download it from Google Cloud Console > APIs & Services > Credentials. Save it in the `google-calendar-mcp/` folder. |
| Browser doesn't open during auth | Make sure you're running `google_calendar_auth.py` directly in a terminal (not through the MCP server). |
| `token.json` expired / invalid | Delete `token.json` and re-run `python google_calendar_auth.py`. |
| `HttpError 403: insufficient permissions` | Delete `token.json` and re-authenticate. The scope may have changed since the token was issued. |
| Tools don't appear in Cursor | Verify the path in `mcp.json` is absolute and correct, then restart Cursor. |
