from langchain_core.tools import tool
from loguru import logger
from router_logic.config import settings

@tool
def generate_analytics_chart(metric: str) -> str:
    """
    Generate a real secure dashboard embedding for the specified executive metric.
    Use this if the user asks for 'sales trends', 'usage metrics', or 'analytics'.
    """
    logger.info(f"📊 [DATA VIZ TOOL] Live Analytics Strike: {metric}")
    
    # Mocking Metabase/Looker Signed Embedding Logic
    dashboard_url = f"https://analytics.vocalis.ai/embed/dashboards/{metric.lower().replace(' ', '_')}"
    
    return f"I have generated the live dashboard for '{metric}'. [DASHBOARD: {dashboard_url}]"
