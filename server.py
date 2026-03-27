import subprocess
from datetime import datetime
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("mac-calendar")


def escape_applescript_string(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def normalize_datetime_str(dt_str: str) -> str:
    """
    Accept:
    - YYYY-MM-DD HH:MM
    - YYYY-MM-DD HH:MM:SS
    - YYYY-MM-DDTHH:MM
    - YYYY-MM-DDTHH:MM:SS
    Return normalized: YYYY-MM-DD HH:MM:SS
    """
    candidates = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M",
    ]
    raw = dt_str.strip()
    for fmt in candidates:
        try:
            dt = datetime.strptime(raw, fmt)
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    raise ValueError(
        "Invalid datetime format. Use YYYY-MM-DD HH:MM[:SS] or YYYY-MM-DDTHH:MM[:SS]."
    )


def build_applescript_date(var_name: str, dt_str: str) -> str:
    """
    dt_str format: YYYY-MM-DD HH:MM:SS
    """
    dt = datetime.strptime(normalize_datetime_str(dt_str), "%Y-%m-%d %H:%M:%S")
    return f"""
set {var_name} to current date
set year of {var_name} to {dt.year}
set month of {var_name} to {dt.month}
set day of {var_name} to {dt.day}
set hours of {var_name} to {dt.hour}
set minutes of {var_name} to {dt.minute}
set seconds of {var_name} to {dt.second}
"""


def run_applescript(script: str) -> tuple[bool, str]:
    try:
        result = subprocess.run(
            ["osascript", "-"],
            input=script,
            capture_output=True,
            text=True,
            check=True,
        )
        return True, (result.stdout.strip() or "OK")
    except subprocess.CalledProcessError as e:
        return False, (
            "AppleScript failed.\n"
            f"stderr: {e.stderr.strip()}\n"
            f"stdout: {e.stdout.strip()}"
        )
    except Exception as e:
        return False, f"Unexpected error: {e}"


def resolve_calendar_script(calendar_name: str) -> str:
    safe_calendar_name = escape_applescript_string(calendar_name)
    return f"""
    if exists calendar "{safe_calendar_name}" then
        set targetCalendar to calendar "{safe_calendar_name}"
    else
        set targetCalendar to first calendar
    end if
"""


@mcp.tool()
def create_calendar_event(
    title: str,
    start_time: str,
    end_time: str,
    location: str = "",
    notes: str = "",
    calendar_name: str = "Calendar",
) -> str:
    """
    Create an event in macOS Calendar.

    Args:
        title: Event title
        start_time: Format YYYY-MM-DD HH:MM:SS
        end_time: Format YYYY-MM-DD HH:MM:SS
        location: Event location
        notes: Event notes
        calendar_name: Target calendar name, default is 'Calendar'
    """
    safe_title = escape_applescript_string(title)
    safe_location = escape_applescript_string(location)
    safe_notes = escape_applescript_string(notes)

    script = f'''
tell application "Calendar"
    {build_applescript_date("startDate", start_time)}
    {build_applescript_date("endDate", end_time)}

    {resolve_calendar_script(calendar_name)}

    make new event at end of events of targetCalendar with properties {{summary:"{safe_title}", start date:startDate, end date:endDate, location:"{safe_location}", description:"{safe_notes}"}}
end tell
'''

    ok, message = run_applescript(script)
    if ok:
        return (
            f"Event created successfully.\n"
            f"Title: {title}\n"
            f"Start: {start_time}\n"
            f"End: {end_time}\n"
            f"Location: {location or 'N/A'}\n"
            f"Calendar: {calendar_name}\n"
            f"AppleScript output: {message}"
        )
    return f"Failed to create event.\n{message}"


@mcp.tool()
def list_calendar_events(
    start_time: str = "",
    end_time: str = "",
    calendar_name: str = "Calendar",
) -> str:
    """
    List events in a date range.
    If start_time/end_time are omitted, defaults to today 00:00:00-23:59:59.
    """
    if not start_time and not end_time:
        today = datetime.now().strftime("%Y-%m-%d")
        start_time = f"{today} 00:00:00"
        end_time = f"{today} 23:59:59"
    elif bool(start_time) != bool(end_time):
        return "Invalid arguments: start_time and end_time must be provided together."

    script = f'''
tell application "Calendar"
    {build_applescript_date("rangeStart", start_time)}
    {build_applescript_date("rangeEnd", end_time)}
    {resolve_calendar_script(calendar_name)}

    set matchedEvents to every event of targetCalendar whose start date ≥ rangeStart and start date ≤ rangeEnd
    if (count of matchedEvents) is 0 then
        return "NO_EVENTS"
    end if

    set outputLines to {{}}
    repeat with e in matchedEvents
        set lineText to (uid of e) & " | " & (summary of e) & " | " & ((start date of e) as string) & " -> " & ((end date of e) as string)
        set end of outputLines to lineText
    end repeat
    set AppleScript's text item delimiters to linefeed
    set outText to outputLines as text
    set AppleScript's text item delimiters to ""
    return outText
end tell
'''
    ok, message = run_applescript(script)
    if not ok:
        return f"Failed to list events.\n{message}"
    if message == "NO_EVENTS":
        return "No events found in the given range."
    return f"Events found:\n{message}"


@mcp.tool()
def list_today_events(calendar_name: str = "Calendar") -> str:
    """
    List today's events in local time.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    return list_calendar_events(
        start_time=f"{today} 00:00:00",
        end_time=f"{today} 23:59:59",
        calendar_name=calendar_name,
    )


@mcp.tool()
def update_calendar_event(
    event_uid: str,
    title: str = "",
    start_time: str = "",
    end_time: str = "",
    location: str = "",
    notes: str = "",
    calendar_name: str = "Calendar",
) -> str:
    """
    Update an existing event by UID.
    """
    safe_uid = escape_applescript_string(event_uid)
    safe_title = escape_applescript_string(title)
    safe_location = escape_applescript_string(location)
    safe_notes = escape_applescript_string(notes)

    start_block = (
        build_applescript_date("newStartDate", start_time) if start_time.strip() else ""
    )
    end_block = build_applescript_date("newEndDate", end_time) if end_time.strip() else ""

    script = f'''
tell application "Calendar"
    {resolve_calendar_script(calendar_name)}
    set matchedEvents to every event of targetCalendar whose uid is "{safe_uid}"
    if (count of matchedEvents) is 0 then
        return "NOT_FOUND"
    end if
    set targetEvent to first item of matchedEvents

    {start_block}
    {end_block}

    if "{safe_title}" is not "" then set summary of targetEvent to "{safe_title}"
    if "{safe_location}" is not "" then set location of targetEvent to "{safe_location}"
    if "{safe_notes}" is not "" then set description of targetEvent to "{safe_notes}"
    {"if true then set start date of targetEvent to newStartDate" if start_time.strip() else ""}
    {"if true then set end date of targetEvent to newEndDate" if end_time.strip() else ""}

    return "UPDATED"
end tell
'''
    ok, message = run_applescript(script)
    if not ok:
        return f"Failed to update event.\n{message}"
    if message == "NOT_FOUND":
        return f"Event not found for uid: {event_uid}"
    return f"Event updated successfully. uid={event_uid}"


@mcp.tool()
def delete_calendar_event(
    event_uid: str,
    calendar_name: str = "Calendar",
) -> str:
    """
    Delete an event by UID.
    """
    safe_uid = escape_applescript_string(event_uid)
    script = f'''
tell application "Calendar"
    {resolve_calendar_script(calendar_name)}
    set matchedEvents to every event of targetCalendar whose uid is "{safe_uid}"
    if (count of matchedEvents) is 0 then
        return "NOT_FOUND"
    end if
    set targetEvent to first item of matchedEvents
    delete targetEvent
    return "DELETED"
end tell
'''
    ok, message = run_applescript(script)
    if not ok:
        return f"Failed to delete event.\n{message}"
    if message == "NOT_FOUND":
        return f"Event not found for uid: {event_uid}"
    return f"Event deleted successfully. uid={event_uid}"


@mcp.tool()
def get_current_datetime() -> str:
    """
    Get current local datetime for planning/scheduling.
    """
    now = datetime.now()
    return (
        f"Current local datetime: {now.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Current date: {now.strftime('%Y-%m-%d')}\n"
        f"Current time: {now.strftime('%H:%M:%S')}\n"
        f"Current year: {now.strftime('%Y')}\n"
        f"Current month: {now.strftime('%m')}\n"
        f"Current day: {now.strftime('%d')}"
    )


if __name__ == "__main__":
    mcp.run()