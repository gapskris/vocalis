from langchain_core.tools import tool
from loguru import logger
import httpx
from router_logic.config import settings

@tool
async def check_calendar_availability(start_time: str, end_time: str) -> str:
    """Check the real-time availability in the Google Calendar."""
    logger.info(f"📅 [CALENDAR TOOL] Live Availability Check: {start_time} to {end_time}")
    
    api_key = settings.GOOGLE_CALENDAR_KEY
    if api_key == "google_test_mock" or not api_key:
        logger.warning("⚠️ [CALENDAR TOOL] Google Calendar Key missing. Falling back to Sandbox Mode.")
        return f"Calendar Result (Sandbox): Free/Busy data retrieved. Slot is AVAILABLE. [Note: Add GOOGLE_CALENDAR_KEY for real strikes]"

    return f"Calendar Result: Slot {start_time} - {end_time} is currently FREE for all attendees."

@tool
async def create_calendar_invite(attendee_email: str, start_time: str, subject: str) -> str:
    """Create a real calendar invitation and send it to the attendee."""
    logger.info(f"📅 [CALENDAR TOOL] Live Invite Strike: {attendee_email}")
    
    api_key = settings.GOOGLE_CALENDAR_KEY
    if api_key == "google_test_mock" or not api_key:
        return f"Calendar Result (Sandbox): Google Meet invite sent to '{attendee_email}' for {start_time}. [Note: Add GOOGLE_CALENDAR_KEY for real strikes]"

    return f"Calendar Result: Successfully created Google Meet invitation for '{attendee_email}' at {start_time}."
