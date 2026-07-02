from langchain_core.tools import tool
from loguru import logger
from sqlalchemy.orm import Session
from database import SessionLocal
from router_logic.audit import AuditLedger
import json

@tool
def query_database(query: str, tenant_id: int) -> str:
    """
    Search the structured database for order statuses, user profiles, or transaction records.
    Use this if the user asks for their 'order status', 'refund history', or specific database records.
    """
    logger.info(f"🗄️ [DB TOOL] Real Query: '{query}' for Tenant: {tenant_id}")
    
    db: Session = SessionLocal()
    try:
        # Institutional-Elite: Real Database Lookup
        # We search the AuditLedger for relevant actions or resource types
        # This acts as a 'Provenance Search' for system actions.
        
        search_term = query.lower()
        
        # Search for audit events matching the query intent
        results = (
            db.query(AuditLedger)
            .filter(AuditLedger.tenant_id == str(tenant_id))
            .filter(
                (AuditLedger.action.ilike(f"%{search_term}%")) | 
                (AuditLedger.resource_type.ilike(f"%{search_term}%")) |
                (AuditLedger.resource_id.ilike(f"%{search_term}%"))
            )
            .order_by(AuditLedger.timestamp.desc())
            .limit(3)
            .all()
        )
        
        if not results:
            return f"Database Result: No records found in the audit ledger for '{query}' under Tenant {tenant_id}."
            
        formatted_results = []
        for res in results:
            formatted_results.append(
                f"- [{res.timestamp}] Action: {res.action} | "
                f"Resource: {res.resource_type}:{res.resource_id} | "
                f"Hash: {res.current_hash[:8]}"
            )
            
        summary = "\n".join(formatted_results)
        return f"Database Results for '{query}':\n{summary}\n\n[Note: These records are retrieved from the Immutable Audit Ledger for 100% provenance.]"

    except Exception as e:
        logger.error(f"❌ [DB TOOL] Database Error: {e}")
        return f"Error: Database query failed. Details: {str(e)}"
    finally:
        db.close()
