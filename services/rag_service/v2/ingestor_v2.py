import re
from loguru import logger
from typing import Dict, Any, List
from .vector_store_v2 import VectorStoreV2

class IngestorV2:
    """
    Vocalis V2: Structured Ingestor.
    Harvests "Deterministic Markers" from documents during ingestion 
    to enable Vectorless RAG precision.
    """

    def __init__(self):
        self.vector_store = VectorStoreV2()
        
        # Institutional-Elite: Robust Domain Markers (Regex)
        # Optimized for high-fidelity extraction in regulated domains.
        self.PATTERNS = {
            "legal": [
                r"(?i)(Section|Sección|Article|Artículo)\s?(\d+(?:\.\d+)*)",
                r"(?i)Clause\s?(\d+(?:\.\d+)*)",
                r"(?i)(Paragraph|Párrafo|Paragraphe)\s?(\d+(?:\.\d+)*)",
                r"(?i)Exhibit\s?([A-Z0-9\-]+)"
            ],
            "medical": [
                r"(?i)ICD-10(?:\s?Code)?\s?([A-Z]\d{1,2}(?:\.\d+)*)",
                r"(?i)Code\s?([A-Z]\d{2,6})",
                r"(?i)Protocol\s?(\d{3,8})"
            ],
            "finance": [
                r"(?i)Item\s?(\d+(?:\.\d+)*)",
                r"(?i)Form\s?(10-K|10-Q|8-K)",
                r"(?i)Ticker:\s?([A-Z]{1,5})",
                r"(?i)(Section|Regulatory|Rule)\s?(\d+(?:\.\d+)*)"
            ]
        }

    def _harvest_markers(self, text: str, vertical: str = "general") -> Dict[str, List[str]]:
        """
        Surgically extracts domain-specific markers from raw text.
        """
        markers = {}
        if vertical not in self.PATTERNS:
            return markers

        for pattern in self.PATTERNS[vertical]:
            matches = re.findall(pattern, text)
            if matches:
                for match in matches:
                    if isinstance(match, tuple):
                        # match[0] is the term (Section/Artículo/etc)
                        # match[1] is the value
                        term = match[0].lower()
                        value = match[1]
                        marker_key = f"v2_{term}"
                        if marker_key not in markers:
                            markers[marker_key] = []
                        markers[marker_key].append(value)
                    else:
                        # Fallback for simple patterns
                        marker_raw = re.search(r"[a-zA-Z0-9\-]+", pattern.replace("(?i)", "")).group(0)
                        marker_key = f"v2_{marker_raw.lower()}"
                        if marker_key not in markers:
                            markers[marker_key] = []
                        markers[marker_key].append(match)
        
        return markers

    async def ingest_document_v2(
        self, 
        text: str, 
        collection_name: str, 
        vertical: str = "general",
        metadata: Dict[str, Any] = None
    ):
        """
        Ingests a document with V2 enhancements.
        """
        logger.info(f"📥 [V2 INGESTOR] Processing doc for Vertical: {vertical}")
        v2_markers = self._harvest_markers(text, vertical)
        
        final_metadata = metadata or {}
        final_metadata.update(v2_markers)
        final_metadata["v2_hardened"] = True
        
        await self.vector_store.ensure_v2_collection(collection_name)
        logger.info(f"✅ [V2 INGESTOR] Harvested Markers: {v2_markers}")
        
        return {
            "status": "PROCESSED_V2",
            "markers_harvested": list(v2_markers.keys()),
            "metadata_preview": final_metadata
        }
