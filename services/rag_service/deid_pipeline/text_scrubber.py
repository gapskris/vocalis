import re
from loguru import logger
from typing import Optional
from .ner_classifier import NERClassifier

class TextDeidentifier:
    def __init__(self, ner_classifier: Optional[NERClassifier] = None):
        """
        Initializes the TextDeidentifier with an optional custom NERClassifier.
        """
        self.ner_classifier = ner_classifier or NERClassifier()

    def scrub_text(self, text: str) -> str:
        """
        Redacts PHI in text documents by replacing sensitive tokens with [REDACTED_...] tags.
        """
        if not text or len(text.strip()) < 2:
            return text

        # 1. Regex de-identification for dates and standard identifiers (e.g. SSNs)
        text = self.ner_classifier.date_regex.sub("[REDACTED_DATE]", text)
        text = self.ner_classifier.id_regex.sub("[REDACTED_ID]", text)

        # 2. Stanford NER for Names, Locations, Hospitals, etc.
        try:
            # We split the text by line to preserve document structure and keep input sequence length small
            lines = text.split("\n")
            scrubbed_lines = []

            for line in lines:
                line_stripped = line.strip()
                if not line_stripped or len(line_stripped) < 2:
                    scrubbed_lines.append(line)
                    continue

                # Run Hugging Face token-classification pipeline on each line
                entities = self.ner_classifier.nlp_pipeline(line)

                if entities:
                    # Sort entities by start offset descending to substitute text from right to left
                    # (This prevents character indexes from shifting)
                    sorted_entities = sorted(entities, key=lambda x: x.get("start", 0), reverse=True)
                    
                    for ent in sorted_entities:
                        # Only redact if classification confidence exceeds threshold
                        if ent.get("score", 0.0) >= 0.5:
                            start = ent.get("start")
                            end = ent.get("end")
                            entity_type = ent.get("entity", "PHI")
                            label = entity_type.split("-")[-1].upper()

                            # If it matches name/demographics tags
                            if label in ("PATIENT", "DOCTOR", "HOSPITAL", "ADDRESS", "PHONE", "ID", "SSN", "LOCATION", "NAME"):
                                line = line[:start] + f"[REDACTED_{label}]" + line[end:]

                scrubbed_lines.append(line)

            text = "\n".join(scrubbed_lines)

        except Exception as e:
            logger.error(f"[TextDeidentifier] NER text scrubbing failed: {e}")

        return text
