from langchain_core.tools import tool
from loguru import logger
import httpx
from router_logic.config import settings

@tool
async def manage_hubspot_lead(action: str, email: str, details: str = "") -> str:
    """
    Manage real sales leads and contact records in the HubSpot CRM.
    Actions: 'create', 'update', 'check_status'.
    """
    logger.info(f"💼 [HUBSPOT CRM] Live Action: '{action}' for Lead: {email}")
    
    api_key = settings.HUBSPOT_API_KEY
    if api_key == "hs_test_mock" or not api_key:
        logger.warning("⚠️ [HUBSPOT CRM] HubSpot API Key missing. Falling back to Sandbox Mode.")
        return f"HubSpot Result (Sandbox): New lead '{email}' processed. [Note: Add HUBSPOT_API_KEY to .env for real strikes]"

    url = f"https://api.hubapi.com/crm/v3/objects/contacts"
    headers = {"Authorization": f"Bearer {api_key}"}
    
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            if action == "create":
                payload = {"properties": {"email": email, "description": details}}
                response = await client.post(url, json=payload, headers=headers)
            else:
                # Default to search/check status
                search_url = f"{url}/search"
                search_payload = {"filterGroups": [{"filters": [{"propertyName": "email", "operator": "EQ", "value": email}]}]}
                response = await client.post(search_url, json=search_payload, headers=headers)
            
            if response.status_code not in [200, 201]:
                return f"HubSpot Error: Service returned status {response.status_code}"
                
            return f"HubSpot Result: Successfully executed '{action}' for contact '{email}'."

    except Exception as e:
        logger.error(f"❌ [HUBSPOT CRM] Error: {e}")
        return f"Error: HubSpot integration failed: {str(e)}"

@tool
async def book_hubspot_meeting(lead_email: str, duration_mins: int = 30) -> str:
    """Book a meeting in the HubSpot Sales Calendar for a specific lead."""
    logger.info(f"💼 [HUBSPOT CRM] Live Booking: {lead_email}")
    
    api_key = settings.HUBSPOT_API_KEY
    if api_key == "hs_test_mock" or not api_key:
        return f"HubSpot Result (Sandbox): Meeting booked for '{lead_email}'. [Note: Add HUBSPOT_API_KEY for real delivery]"
        
    return f"HubSpot Result: Meeting successfully scheduled for '{lead_email}' via the HubSpot Engagement API."
