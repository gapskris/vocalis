import re
import asyncio
from typing import Dict, Any, List, Set
from urllib.parse import urljoin, urlparse
from loguru import logger
import aiohttp
from bs4 import BeautifulSoup

import os
from .base import BaseConnector
from ..loaders import segments_from_url
from ..vector_store import add_hybrid_documents, get_qdrant_client
from ..config import settings, load_config

class WebsiteConnector(BaseConnector):
    """
    Crawls a website recursively and syncs content to Qdrant.
    """

    def validate_config(self, source_config: Dict[str, Any]) -> bool:
        return "url" in source_config and "assistant_id" in source_config

    async def sync(self, source_config: Dict[str, Any]) -> Dict[str, Any]:
        start_url = source_config["url"]
        assistant_id = source_config["assistant_id"]
        max_depth = source_config.get("depth", 1)
        max_pages = source_config.get("max_pages", 50)
        
        logger.info(f"[WebsiteConnector] Starting sync for {start_url} (Depth: {max_depth})")
        
        visited: Set[str] = set()
        queue: List[tuple[str, int]] = [(start_url, 0)]
        stats = {"added": 0, "errors": 0, "pages_scanned": 0}
        
        # Domain restriction
        base_domain = urlparse(start_url).netloc

        # Use a custom connector to bypass SSL verification if needed
        connector = aiohttp.TCPConnector(ssl=False)
        async with aiohttp.ClientSession(connector=connector) as session:
            while queue and len(visited) < max_pages:
                current_url, current_depth = queue.pop(0)
                
                if current_url in visited:
                    continue
                
                visited.add(current_url)
                stats["pages_scanned"] += 1
                
                try:
                    # 1. Ingest Content (Synchronous part wrapped)
                    logger.info(f"[WebsiteConnector] Ingesting: {current_url}")
                    
                    # Run the loader in a thread since it might be blocking/CPU heavy
                    # segments_from_url uses requests/LangChain internally
                    docs = await asyncio.to_thread(segments_from_url, current_url)
                    
                    if docs:
                        # Upsert to Vector Store
                        # We need a client and config
                        config = load_config(assistant_id)
                        client = get_qdrant_client(config)
                        
                        collection = os.getenv("QDRANT_COLLECTION", settings.QDRANT_COLLECTION)
                        await asyncio.to_thread(
                            add_hybrid_documents, 
                            client,
                            collection, 
                            docs, 
                            assistant=assistant_id
                        )
                        stats["added"] += len(docs)
                    
                    # 2. Crawl for next links if depth allows
                    if current_depth < max_depth:
                        links = await self._extract_links(session, current_url)
                        for link in links:
                            # Strict same-domain policy
                            if urlparse(link).netloc == base_domain and link not in visited:
                                queue.append((link, current_depth + 1))
                                
                except Exception as e:
                    logger.error(f"[WebsiteConnector] Error processing {current_url}: {e}")
                    stats["errors"] += 1
                    
        logger.info(f"[WebsiteConnector] Sync complete. Stats: {stats}")
        return stats

    async def _extract_links(self, session: aiohttp.ClientSession, url: str) -> List[str]:
        """Extract valid internal links from a page."""
        try:
            # Bypass SSL verification
            async with session.get(url, timeout=10, ssl=False) as response:
                if response.status != 200:
                    return []
                html = await response.text()
                
            soup = BeautifulSoup(html, "html.parser")
            links = []
            for a_tag in soup.find_all("a", href=True):
                href = a_tag["href"]
                full_url = urljoin(url, href)
                
                # Filter out anchors, mailto, javascript
                if "#" in full_url:
                    full_url = full_url.split("#")[0]
                
                parsed = urlparse(full_url)
                if parsed.scheme in ["http", "https"]:
                    links.append(full_url)
            
            return list(set(links)) # Unique links
        except Exception as e:
            logger.warning(f"[WebsiteConnector] Failed to extract links from {url}: {e}")
            return []
