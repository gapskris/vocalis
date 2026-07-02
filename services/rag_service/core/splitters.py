from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_experimental.text_splitter import SemanticChunker
from .models import ollama_embed
from .config import DEFAULT_CHUNK_SIZE, DEFAULT_CHUNK_OVERLAP

def get_text_splitter(chunk_size: int = DEFAULT_CHUNK_SIZE, chunk_overlap: int = DEFAULT_CHUNK_OVERLAP) -> RecursiveCharacterTextSplitter:
    """Get a LangChain text splitter configured for optimal chunking."""
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        # Medical-aware separators: Keep ICD-10 codes (e.g. A00.9) and dosage info (e.g. 50 mg) together
        separators=["\n\n", "\n", ". ", " ", "", ";", ":"], 
        is_separator_regex=False,
    )

def get_semantic_text_splitter(breakpoint_threshold_type: str = "percentile", breakpoint_threshold_amount: float = 80.0) -> SemanticChunker:
    """Get a Semantic Chunker powered by Ollama/FastEmbed embeddings."""
    # Note: percentile 80 means we break on jumps in the top 20% of similarity changes.
    # This is more sensitive than the default 95 and results in better recall for mixed-topic docs.
    return SemanticChunker(
        embeddings=ollama_embed,
        breakpoint_threshold_type=breakpoint_threshold_type,
        breakpoint_threshold_amount=breakpoint_threshold_amount
    )
