from .email import send_email
from .rag import search_knowledge_base
from .crm import manage_hubspot_lead, book_hubspot_meeting as update_crm
from .db import query_database as db_write
from .stripe import process_stripe_refund, check_refund_status, generate_checkout_link
from .products import search_products
from .jira import create_support_ticket, check_ticket_status
from .hitl import escalate_to_human_sync, escalate_to_human_async
from .calendar import check_calendar_availability, create_calendar_invite
from .web import search_the_web
from .devops import provision_cloud_resource
from .data_viz import generate_analytics_chart
from .standard_proxy import execute_institutional_action

# Institutional-Elite: Tool Registry (The Action Layer)
AVAILABLE_TOOLS = [
    send_email, 
    search_knowledge_base, 
    manage_hubspot_lead, 
    update_crm, 
    db_write,
    process_stripe_refund,
    check_refund_status,
    create_support_ticket,
    check_ticket_status,
    escalate_to_human_sync,
    escalate_to_human_async,
    check_calendar_availability,
    create_calendar_invite,
    search_the_web,
    provision_cloud_resource,
    generate_analytics_chart,
    search_products,
    generate_checkout_link,
    execute_institutional_action
]
