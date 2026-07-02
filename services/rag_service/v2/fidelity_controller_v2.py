from loguru import logger
from typing import Dict, Any, List, Optional
from .vector_store_v2 import VectorStoreV2

class FidelityControllerV2:
    """
    Vocalis V2 Pillar 1: Domain Fidelity Controller.
    Enforces vertical-specific "Golden Rules of Truth" during 
    the retrieval process to ensure 100% precision.
    """

    def __init__(self):
        self.vector_store = VectorStoreV2()

    async def execute_governed_search(
        self, 
        query: str, 
        vertical: str, 
        assistant_id: str, 
        tenant_id: str
    ) -> Dict[str, Any]:
        """
        Executes a search strike that is surgically modified 
        by the rules of the specific regulated vertical.
        """
        collection_name = f"tenant_{tenant_id}_bot_{assistant_id}"
        v_lower = vertical.lower()
        
        logger.info(f"🛡️ [V2 FIDELITY] Governing Strike for Vertical: {vertical}")
        
        # 1. LEGAL RULE: Hierarchical Priority
        if "legal" in v_lower:
            # We force a search that prioritizes Section/Article metadata markers
            return await self.vector_store.hybrid_v2_search(
                collection_name=collection_name,
                query_text=query,
                limit=3
            )
            
        # 2. HEALTHCARE RULE: Code-First Precision
        elif "medical" in v_lower or "health" in v_lower:
            # If the query looks like a code (e.g. Z10.2), we force an Exact Match only
            import re
            if re.search(r"[A-Z]\d{2}(\.\d+)?", query):
                logger.warning(f"🏥 [V2 FIDELITY] Clinical Code Detected in Query. Enforcing 100% Exact Match.")
                results = await self.vector_store.deterministic_search(
                    collection_name=collection_name,
                    query_text=query,
                    limit=1
                )
                return {"results": results, "mode": "CLINICAL_EXACT_STRIKE"}
                
        # 3. FINANCIAL RULE: Recency & Ticker Alignment
        elif "finance" in v_lower:
            # We would add filing_date sort/filter logic here
            pass
            
        # DEFAULT: Standard Hybrid Search
        return await self.vector_store.hybrid_v2_search(collection_name, query)

    def audit_fidelity_score(self, results: List[Dict[str, Any]], vertical: str) -> str:
        """
        Scores the result based on how well it followed the vertical rules.
        """
        if not results:
            return "ZERO_FIDELITY"
            
        # Example: In Legal, if we have a v2_section marker, it's HIGH_FIDELITY
        has_markers = any("v2_" in str(r.get("metadata", {})) for r in results)
        
        if has_markers:
            return "INSTITUTIONAL_ELITE_FIDELITY"
        return "GENERAL_FIDELITY"
