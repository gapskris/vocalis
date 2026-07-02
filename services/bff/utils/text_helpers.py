import re

SMALL_TALK_PATTERNS = [
    r"^(hi|hello|hey|greetings|howdy|hola|bonjour|yo|sup)(\s+|[!?.]|$)",
    r"^how are you(\s+|[!?.]|$)",
    r"^what's up(\s+|[!?.]|$)",
    r"^(thanks|thank you|thx|cheers)(\s+|[!?.]|$)",
    r"^who (are|is) (you|this)(\s+|[!?.]|$)",
    r"^what (can you|do you) do(\s+|[!?.]|$)",
    r"^good (morning|afternoon|evening|night)(\s+|[!?.]|$)",
    r"^(bye|goodbye|see you|later|gn)(\s+|[!?.]|$)"
]

def is_greetings_query(text: str) -> bool:
    """Check if the input text matches common greeting or small talk patterns."""
    if not text: return True
    cleaned = text.strip().lower()
    for pattern in SMALL_TALK_PATTERNS:
        if re.match(pattern, cleaned): return True
    return False

def sanitize_html(text: str) -> str:
    """Replace <br> with a space; strip all other HTML inline tags."""
    if not text: return ""
    text = re.sub(r'<br\s*/?>', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'</?(?:b|i|p|span|div|strong|em)\b[^>]*>', '', text, flags=re.IGNORECASE)
    return text

def post_process_llm_response(text: str) -> str:
    """
    Centralized post-processing for LLM responses:
    1. Replaces '### Header' with '**Header**'
    2. Replaces '* **' or similar with '• '
    3. Deduplicates the 'References:' block by URL/Content and re-indexes citations.
    """
    if not text: return ""

    # 1. Bullet Cleaning: '* **Text**' -> '• **Text**'
    # Ensuring consistent bullet symbols and spacing
    text = re.sub(r'^\s*[-*+]\s+', r'• ', text, flags=re.MULTILINE)
    
    # Optional: Fix common double-bolding if it occurs, but keep user's intended bolding
    # text = re.sub(r'• \*\*(.*?)\*\*', r'• \1', text, flags=re.MULTILINE) # commented out to keep bold headers in lists


    # 3. Reference Deduplication
    if "References:" in text:
        # Avoid splitting if References is just mentioned in passing
        ref_match = re.search(r"\n\nReferences:\n", text)
        if not ref_match:
             ref_match = re.search(r"\nReferences:\n", text)
        
        if ref_match:
            split_pos = ref_match.start()
            body = text[:split_pos]
            ref_block = text[split_pos + len(ref_match.group(0)):]

            # Extract all references: [n] Content
            ref_lines = re.findall(r'\[(\d+)\]\s+(.*)', ref_block)
            if ref_lines:
                unique_refs = []
                seen_content = {} # content -> new_index
                old_to_new_map = {} # old_index -> new_index

                for old_idx, content in ref_lines:
                    content_clean = content.strip()
                    if content_clean not in seen_content:
                        new_idx = len(unique_refs) + 1
                        unique_refs.append(content_clean)
                        seen_content[content_clean] = new_idx
                    
                    old_to_new_map[old_idx] = seen_content[content_clean]

                # Update citations in the body
                # Sort keys descending to avoid partial replacement (e.g. [11] vs [1])
                sorted_old_indices = sorted(old_to_new_map.keys(), key=int, reverse=True)
                
                # We use a placeholder to avoid overlapping replacements
                for old_idx in sorted_old_indices:
                    new_idx = old_to_new_map[old_idx]
                    body = body.replace(f"[{old_idx}]", f"___REF{new_idx}___")

                # Restore from placeholders
                body = re.sub(r'___REF(\d+)___', r'[\1]', body)

                # Re-build references block
                new_ref_block = "\n\nReferences:\n"
                for i, content in enumerate(unique_refs, 1):
                    new_ref_block += f"[{i}] {content}\n"
                
                text = body.strip() + new_ref_block

    return text
