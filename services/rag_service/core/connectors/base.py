from abc import ABC, abstractmethod
from typing import List, Dict, Any

class BaseConnector(ABC):
    """Abstract base class for all knowledge connectors."""

    @abstractmethod
    async def sync(self, source_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sync data from the source to the vector store.
        
        Args:
            source_config: Configuration dict (e.g. {"url": "...", "depth": 2})
            
        Returns:
            Dict with sync stats (e.g. {"added": 10, "errors": 0})
        """
        pass
    
    @abstractmethod
    def validate_config(self, source_config: Dict[str, Any]) -> bool:
        """Validate if the configuration is sufficient for this connector."""
        pass
