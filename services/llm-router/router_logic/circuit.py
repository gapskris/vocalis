import os
import json
import time
import redis
from enum import Enum
from typing import Dict, Optional
from loguru import logger

class CircuitState(Enum):
    CLOSED = "CLOSED"      # Normal operation
    OPEN = "OPEN"          # Provider is down, skip it
    HALF_OPEN = "HALF_OPEN" # Testing if provider is back up

class ProviderCircuit:
    def __init__(self, name: str, failure_threshold: int = 3, recovery_timeout: int = 60, redis_client: Optional[redis.Redis] = None):
        self.name = name
        self.state = CircuitState.CLOSED
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = 0
        self.last_success_time = 0
        self.redis = redis_client
        self._redis_key = f"vocalis:circuit:{name}"
        self._load_state()

    def _load_state(self):
        """Sync state from Redis if available."""
        if not self.redis: return
        try:
            data = self.redis.get(self._redis_key)
            if data:
                state_data = json.loads(data)
                self.state = CircuitState(state_data.get("state", "CLOSED"))
                self.failure_count = state_data.get("failure_count", 0)
                self.last_failure_time = state_data.get("last_failure_time", 0)
        except Exception as e:
            logger.warning(f"Failed to load circuit state from Redis: {e}")

    def _save_state(self):
        """Persist state to Redis if available."""
        if not self.redis: return
        try:
            state_data = {
                "state": self.state.value,
                "failure_count": self.failure_count,
                "last_failure_time": self.last_failure_time
            }
            self.redis.setex(self._redis_key, 3600, json.dumps(state_data)) # 1 hour TTL
        except Exception as e:
            logger.warning(f"Failed to save circuit state to Redis: {e}")

    def can_try(self) -> bool:
        self._load_state() # Fresh sync before check
        if self.state == CircuitState.CLOSED:
            return True
        
        if self.state == CircuitState.OPEN:
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = CircuitState.HALF_OPEN
                self._save_state()
                logger.info(f"Circuit for {self.name} moving to HALF_OPEN for probing")
                return True
            return False
        
        return self.state == CircuitState.HALF_OPEN

    def report_success(self):
        if self.state != CircuitState.CLOSED:
            logger.info(f"Circuit for {self.name} CLOSED due to success")
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_success_time = time.time()
        self._save_state()

    def report_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.state == CircuitState.HALF_OPEN:
            logger.warning(f"Probing for {self.name} failed, moving back to OPEN")
            self.state = CircuitState.OPEN
        elif self.failure_count >= self.failure_threshold:
            if self.state != CircuitState.OPEN:
                logger.error(f"Circuit for {self.name} tripped! Moving to OPEN for {self.recovery_timeout}s")
            self.state = CircuitState.OPEN
        self._save_state()

class CircuitBreakerRegistry:
    _instance = None
    _circuits: Dict[str, ProviderCircuit] = {}

    def __init__(self):
        self.redis_host = os.getenv("REDIS_HOST", "127.0.0.1")
        self.redis_port = int(os.getenv("REDIS_PORT", 6389))
        self._redis_client = None

    @property
    def redis(self):
        if self._redis_client is None:
            try:
                self._redis_client = redis.Redis(
                    host=self.redis_host,
                    port=self.redis_port,
                    decode_responses=True,
                    socket_connect_timeout=1
                )
            except Exception:
                return None
        return self._redis_client

    def get_circuit(self, provider: str) -> ProviderCircuit:
        if provider not in self._circuits:
            circuit = ProviderCircuit(name=provider, redis_client=self.redis)
            self._circuits[provider] = circuit
        return self._circuits[provider]

# Global registry instance
registry = CircuitBreakerRegistry()
