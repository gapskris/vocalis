import re
import torch
from transformers import pipeline
from typing import Set, List

class NERClassifier:
    def __init__(self, model_name: str = "StanfordAIMI/stanford-deidentifier-base", device: int = None):
        """
        Initializes the Named Entity Recognition classifier.
        Args:
            model_name: Hugging Face model identifier.
            device: CUDA device index (e.g. 0) or -1 for CPU. If None, auto-selects.
        """
        if device is None:
            device = 0 if torch.cuda.is_available() else -1
            
        # Initialize Hugging Face pipeline for token classification
        self.nlp_pipeline = pipeline(
            "token-classification", 
            model=model_name, 
            tokenizer=model_name, 
            device=device
        )
        
        # Clinical terminology allowlist (lowercase) - terms that should never be redacted
        self.clinical_allowlist: Set[str] = {
            "left", "right", "anterior", "posterior", "superior", "inferior",
            "apical", "valve", "atrium", "ventricle", "mode", "frequency", 
            "depth", "gain", "probe", "power", "index", "tissue", "blood", 
            "flow", "pressure", "heart", "rate", "ra", "la", "rv", "lv", "ao", 
            "pa", "laa", "m-mode", "b-mode", "doppler", "focus", "fps", "hz",
            "scale", "dynamic", "range", "octave", "compression", "ecg",
            "sys", "dia", "map", "bpm", "contrast", "image", "frame", "scan",
            "patient", "physician", "doctor", "nurse", "hospital", "clinic",
            "clinical", "chamber", "view", "study", "series", "modality",
            "axis", "plane", "transducer", "output", "reject", "persistence"
        }
        
        # Regex patterns for backup checks (Dates, SSNs, IDs)
        # e.g., 12/12/1980, 1980-12-12, 12-Dec-1980, etc.
        self.date_regex = re.compile(
            r'\b(?:\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4})\b',
            re.IGNORECASE
        )
        # e.g., standard social security numbers, pure digits, or alphanumeric codes containing at least one digit
        self.id_regex = re.compile(
            r'\b(?:\d{3}-\d{2}-\d{4}|\d{6,15}|(?=[A-Z0-9]*\d)[A-Z0-9]{6,15})\b',
            re.IGNORECASE
        )

    def is_clinical_term(self, text: str) -> bool:
        """Checks if a string is a standard medical term from the allowlist."""
        clean_text = text.strip().lower()
        # Direct match or multi-word match check
        if clean_text in self.clinical_allowlist:
            return True
        # Check if it consists entirely of allowed clinical words/numbers
        words = re.findall(r'\b[a-z]+\b', clean_text)
        if words and all(w in self.clinical_allowlist for w in words):
            return True
        return False

    def check_regex_phi(self, text: str) -> bool:
        """Returns True if the text matches common date or identifier patterns."""
        if self.date_regex.search(text):
            return True
        if self.id_regex.search(text):
            return True
        return False

    def is_phi(self, text: str) -> bool:
        """
        Determines whether a given string contains Protected Health Information.
        Uses a combined check of:
          1. Clinical allowlist filtering (skip clinical words)
          2. Regular expression heuristics (Dates, IDs)
          3. Deep learning Named Entity Recognition (NER)
        """
        # Strip and clean input
        text_stripped = text.strip()
        if not text_stripped or len(text_stripped) < 2:
            return False
            
        # 1. Skip if it is a known clinical term
        if self.is_clinical_term(text_stripped):
            return False
            
        # 2. Check regex patterns (high reliability for dates and format-heavy IDs)
        if self.check_regex_phi(text_stripped):
            return True
            
        # 3. Run NER classification
        try:
            # Hugging Face token-classification pipeline returns a list of non-O entities
            entities = self.nlp_pipeline(text_stripped)
            
            # If the model returns entities, check their classification confidence
            if len(entities) > 0:
                # We can require a confidence threshold (e.g., 0.5) to avoid false positives
                for ent in entities:
                    if ent.get("score", 0.0) >= 0.5:
                        return True
        except Exception as e:
            # Fallback in case of pipeline processing error (e.g. string length edge cases)
            pass
            
        return False
