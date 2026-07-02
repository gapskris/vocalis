from loguru import logger
from typing import Dict, Any, Optional
from router_logic.config import settings
from .kimi_synergy_v2 import KimiSynergyV2

class RouterV2:
    """
    Vocalis V2: Domain-Aware Version Router (Hardened with Pillar 3).
    Intelligently routes traffic and applies Kimi Full-Context Synergies.
    """

    REGULATED_VERTICALS = ["legal", "medical", "healthcare", "finance", "compliance"]

    @staticmethod
    def get_rag_endpoint(vertical: str, doc_size: int = 0) -> str:
        """
        Determines the appropriate RAG endpoint or RAG-less bypass.
        """
        # Pillar 3: Kimi Full-Context Bypass
        if KimiSynergyV2.should_bypass_rag(doc_size, vertical):
            logger.info("🚀 [V2 BYPASS] Routing to Kimi 2.6 Full-Context Reasoning.")
            return "KIMI_FULL_CONTEXT"

        v_lower = vertical.lower()
        if any(reg in v_lower for reg in RouterV2.REGULATED_VERTICALS):
            return f"{settings.RAG_SERVICE_URL}/v2/query"
        
        return f"{settings.RAG_SERVICE_URL}/query"

    @staticmethod
    def process_v2_response(raw_response: str, is_voice: bool = False) -> str:
        """
        Applies Pillar 3 Neural Brevity and Formatting to the final response.
        """
        if is_voice:
            return KimiSynergyV2.apply_neural_brevity(raw_response)
        return raw_response

    @staticmethod
    def enrich_v2_payload(query: str, vertical: str, assistant_id: str) -> Dict[str, Any]:
        """
        Determines the appropriate RAG endpoint based on the domain.
        """
        v_lower = vertical.lower()
        if any(reg in v_lower for reg in RouterV2.REGULATED_VERTICALS):
            logger.info(f"🛡️ [V2 ROUTER] Sensitive Domain Detected: '{vertical}'. Routing to V2 Deterministic Engine.")
            return f"{settings.RAG_SERVICE_URL}/v2/query"
        
        logger.info(f"🌐 [V2 ROUTER] Standard Domain: '{vertical}'. Routing to V1 Semantic Engine.")
        return f"{settings.RAG_SERVICE_URL}/query"

    @staticmethod
    def evaluate_routing_complexity(query: str, vertical: str) -> bool:
        """
        Institutional-Elite: Adaptive Cost Throttle.
        Determines if a query requires V2 (High-Precision/High-Cost)
        or can be routed to V1 (Standard/Low-Cost).
        """
        # Rules: If query mentions codes, sections, or articles -> V2 Required.
        v2_triggers = ["section", "sección", "article", "artículo", "item", "form", "icd", "protocol"]
        q_lower = query.lower()
        
        if any(t in q_lower for t in v2_triggers):
            logger.info(f"💎 [V2 THROTTLE] Complexity Detected. Hardening Strike Required.")
            return True
            
        # If query is short or a greeting -> V1 Sufficient
        if len(query.split()) < 5:
            logger.info(f"🍃 [V2 THROTTLE] Low-Complexity Query. Throttling to V1 for Cost Efficiency.")
            return False
            
        # Default: V2 for regulated domains, V1 otherwise
        return vertical in RouterV2.REGULATED_VERTICALS

    @staticmethod
    def execute_institutional_fallback(primary_provider: str) -> str:
        """
        Zenith V2: Institutional Failover.
        Selects an Elite-grade secondary provider if the primary (e.g. Groq) fails.
        """
        FALLBACK_MAP = {
            "groq": "anthropic",  # Failover to Claude for high-reasoning stability
            "openai": "groq",     # Failover to Groq for speed
            "mistral": "openai"
        }
        fallback = FALLBACK_MAP.get(primary_provider, settings.SYSTEM_DEFAULT_PROVIDER)
        logger.warning(f"🔄 [V2 FAILOVER] Primary '{primary_provider}' compromised. Failing over to Institutional Elite: {fallback}")
        return fallback

    @staticmethod
    def enrich_v2_payload(query: str, vertical: str, assistant_id: str) -> Dict[str, Any]:
        """
        Enriches the outbound payload with V2-specific precision markers.
        Incorporates Adaptive Cost Throttling & Failover metadata.
        """
        v2_required = RouterV2.evaluate_routing_complexity(query, vertical)
        
        payload = {
            "query": query,
            "assistant": assistant_id,
            "v2_mode": v2_required,
            "vertical_intent": vertical,
            "deterministic_priority": v2_required,
            "throttle_status": "HIGH_PRECISION" if v2_required else "COST_OPTIMIZED",
            "failover_ready": True,
            "institutional_tier": "ELITE" if v2_required else "STANDARD"
        }
        return payload

    @staticmethod
    async def log_v2_event(db: Any, event_type: str, details: Dict[str, Any]):
        """
        Logs the V2 routing event into the Audit Ledger for provenance.
        """
        # This will be integrated with the AuditManager in the next step
        logger.info(f"📜 [V2 AUDIT] {event_type}: {details}")
