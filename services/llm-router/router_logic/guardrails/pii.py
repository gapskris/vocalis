import spacy
import re
import json
from typing import Tuple, Dict, Any
from loguru import logger

try:
    nlp = spacy.load("en_core_web_sm")
except Exception:
    nlp = None

class PIIAnonymizer:
    """
    Institutional-Elite: Automatic PII/PHI Shield (HIPAA & Privacy Guardrail).
    Uses Regex + SpaCy NER for high-fidelity redaction of personal and medical data.
    """
    
    # Standard PII & PHI (Healthcare) Regex Patterns
    PATTERNS = {
        "EMAIL": r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+",
        "PHONE": r"(\+\d{1,2}\s)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}",
        "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
        "CREDIT_CARD": r"\b(?:\d[ -]*?){13,16}\b",
        "IP_ADDRESS": r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b",
        # --- PHI (Healthcare) Specialized Patterns ---
        "MEDICAL_RECORD_NUMBER": r"\bMRN\s*#?:\s*[A-Z0-9-]{6,12}\b",
        "ICD10_CODE": r"\b[A-TV-Z][0-9][0-9A-Z](?:\.[0-9A-Z]{1,4})?\b",
        "NPI_NUMBER": r"\b[0-9]{10}\b",
        "DEA_NUMBER": r"\b[A-Z]{2}[0-9]{7}\b",
    }

    @staticmethod
    def mask_pii(text: str) -> Tuple[str, Dict[str, int]]:
        """
        Scans text and redacts PII using Regex Patterns + SpaCy NER.
        Returns: (masked_text, detection_counts)
        """
        if not text:
            return text, {}

        stats = {}
        masked_text = text

        # 1. Regex Pass (Patterns)
        for label, pattern in PIIAnonymizer.PATTERNS.items():
            matches = list(re.finditer(pattern, masked_text))
            if matches:
                stats[label] = stats.get(label, 0) + len(matches)
                masked_text = re.sub(pattern, f"[{label}_REDACTED]", masked_text)

        # 2. NER Pass (Named Entities: Names & Locations)
        if nlp:
            doc = nlp(masked_text)
            # Create a list of spans to redact (sorted by start index to avoid offset issues)
            spans_to_redact = []
            for ent in doc.ents:
                if ent.label_ == "PERSON":
                    spans_to_redact.append((ent.start_char, ent.end_char, "[NAME_REDACTED]"))
                    stats["PERSON"] = stats.get("PERSON", 0) + 1
                elif ent.label_ in ["GPE", "FAC", "LOC"]:
                    spans_to_redact.append((ent.start_char, ent.end_char, "[LOCATION_REDACTED]"))
                    stats["LOCATION"] = stats.get("LOCATION", 0) + 1
            
            # Apply redactions in reverse to maintain offsets
            spans_to_redact.sort(key=lambda x: x[0], reverse=True)
            for start, end, label in spans_to_redact:
                masked_text = masked_text[:start] + label + masked_text[end:]

        if stats:
            logger.info(f"🛡️ [PII_SHIELD] Redacted {sum(stats.values())} sensitive items: {stats}")
            
        return masked_text, stats

    @staticmethod
    def anonymize_metadata(metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Deep clean metadata dicts for Audit Ledger storage."""
        if not metadata:
            return {}
        
        # Recursively scan and mask strings in metadata JSON
        # (Simplified for now - only top level)
        clean_meta = {}
        for k, v in metadata.items():
            if isinstance(v, str):
                clean_meta[k], _ = PIIAnonymizer.mask_pii(v)
            elif isinstance(v, dict):
                clean_meta[k] = PIIAnonymizer.anonymize_metadata(v)
            else:
                clean_meta[k] = v
        return clean_meta
