import re
from loguru import logger

# A mapping of colloquial medical/patient terms to formal SNOMED-CT / ICD-10 clinical terms.
MEDICAL_SYNONYMS = {
    "heart attack": ["myocardial infarction", "cardiac arrest", "acute coronary syndrome"],
    "stroke": ["cerebrovascular accident", "cva", "ischemic stroke", "hemorrhagic stroke"],
    "kidney stones": ["nephrolithiasis", "renal calculi", "renal stones"],
    "high blood pressure": ["hypertension", "essential hypertension"],
    "low blood pressure": ["hypotension"],
    "diabetes": ["diabetes mellitus", "type 2 diabetes", "hyperglycemia"],
    "high cholesterol": ["hyperlipidemia", "hypercholesterolemia"],
    "flu": ["influenza", "viral upper respiratory infection"],
    "sore throat": ["pharyngitis", "strep throat"],
    "runny nose": ["rhinitis", "rhinorrhea"],
    "fever": ["pyrexia", "hyperthermia"],
    "cancer": ["malignancy", "neoplasm", "carcinoma"],
    "shortness of breath": ["dyspnea", "respiratory distress"],
    "chest pain": ["angina", "angina pectoris", "cardiac chest pain"],
    "heartburn": ["gastroesophageal reflux disease", "gerd", "acid reflux"],
    "kidney failure": ["renal failure", "acute kidney injury", "end stage renal disease"],
    "gallstones": ["cholelithiasis"],
    "blood clot": ["thrombosis", "deep vein thrombosis", "dvt", "pulmonary embolism"],
    "broken bone": ["fracture", "bone fracture"],
    "joint pain": ["arthralgia", "osteoarthritis", "arthritis"],
    "swelling": ["edema", "lymphedema"],
}

def expand_medical_query(query: str) -> str:
    """
    Expands standard queries containing patient-friendly terms with formal medical synonyms.
    Improves RAG hybrid and semantic search recall on clinical databases.
    """
    if not query:
        return query

    expanded_terms = []
    query_lower = query.lower()

    for patient_term, clinical_syns in MEDICAL_SYNONYMS.items():
        # Match using word boundaries to prevent substring matches (e.g. matching "flu" in "fluid")
        pattern = re.compile(rf"\b{re.escape(patient_term)}\b")
        if pattern.search(query_lower):
            expanded_terms.extend(clinical_syns)

    if expanded_terms:
        # De-duplicate synonyms
        unique_syns = list(set(expanded_terms))
        syn_str = ", ".join(unique_syns)
        expanded_query = f"{query} (synonyms: {syn_str})"
        logger.info(f"[Ontology] Expanded medical query: '{query}' -> '{expanded_query}'")
        return expanded_query

    return query
