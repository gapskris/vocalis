import os
from loguru import logger

from .config import settings

# Phase 35: Smart Embedding Picker
# Standardized to use logic from settings module
provider = settings.get_embedding_provider()
logger.info(f"[models] Initializing embedding provider: {provider}")

if provider == "openai":
    from langchain_openai import OpenAIEmbeddings
    model_name = settings.OPENAI_EMBEDDING_MODEL
    _raw_embed = OpenAIEmbeddings(
        model=model_name,
        api_key=settings.OPENAI_API_KEY
    )
elif provider == "fastembed":
    from langchain_community.embeddings.fastembed import FastEmbedEmbeddings
    model_name = settings.FASTEMBED_EMBEDDING_MODEL
    # Store cache in a stable local directory defined by root/cwd
    cache_dir = os.path.join(os.getcwd(), ".fastembed_cache")
    _raw_embed = FastEmbedEmbeddings(model_name=model_name, cache_dir=cache_dir)
else:
    # Default to Ollama
    model_name = settings.OLLAMA_EMBEDDING_MODEL
    ollama_url = settings.OLLAMA_URL
    
    logger.info(f"[models] Initializing Ollama Embeddings using {model_name} at {ollama_url}")
    from langchain_ollama import OllamaEmbeddings
    _raw_embed = OllamaEmbeddings(
        model=model_name, 
        base_url=ollama_url
    )

# Expose the embedding engine and a backward-compatibility alias for main.py
ollama_embed = _raw_embed
# Tag the provider name onto the object for easier diagnostic reporting
setattr(ollama_embed, 'provider', provider)
embed_query_fn = ollama_embed.embed_query

def get_embed_fn():
    """Returns a function that embeds a single string into a vector."""
    return embed_query_fn
