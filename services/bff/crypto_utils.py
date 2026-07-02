"""
Cryptography utilities for Vocalis
Handles encryption/decryption of sensitive data like API keys
"""

from typing import Optional, Any
from core.config import settings
import os
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

class CryptoManager:
    """Institutional-Elite: Authenticated Encryption with AES-256-GCM."""
    
    def __init__(self, encryption_key: Optional[str] = None):
        """
        Initialize crypto manager with a 256-bit AES key.
        
        Args:
            encryption_key: Base64-encoded 32-byte key.
        """
        key_str = encryption_key or settings.ENCRYPTION_KEY
        
        if not key_str:
            raise ValueError("ENCRYPTION_KEY not set.")
        
        try:
            # AESGCM requires a 32-byte key for AES-256
            self.raw_key = base64.urlsafe_b64decode(key_str.encode() if isinstance(key_str, str) else key_str)
            if len(self.raw_key) != 32:
                # Fallback check: if it's a 32-byte string (Fernet style), we might need to pad or re-key
                # But for Institutional tier, we enforce 256-bit (32 bytes raw)
                raise ValueError(f"Key must be 32 bytes (256-bit). Got {len(self.raw_key)} bytes.")
            
            self.aesgcm = AESGCM(self.raw_key)
        except Exception as e:
            raise ValueError(f"Invalid encryption key for AES-256-GCM: {e}")
    
    def encrypt(self, plaintext: str) -> str:
        """Encrypts using AES-256-GCM with a random 12-byte nonce."""
        if not plaintext:
            raise ValueError("Empty plaintext")
        
        nonce = os.urandom(12)
        ciphertext = self.aesgcm.encrypt(nonce, plaintext.encode(), None)
        
        # Format: base64(nonce + ciphertext)
        return base64.b64encode(nonce + ciphertext).decode()
    
    def decrypt(self, ciphertext_b64: str) -> str:
        """Decrypts AES-256-GCM by extracting the 12-byte nonce."""
        if not ciphertext_b64:
            raise ValueError("Empty ciphertext")
        
        try:
            data = base64.b64decode(ciphertext_b64.encode())
            nonce = data[:12]
            ciphertext = data[12:]
            
            decrypted_bytes = self.aesgcm.decrypt(nonce, ciphertext, None)
            return decrypted_bytes.decode()
        except Exception as e:
            raise ValueError(f"AES-256-GCM Decryption failed: {e}")
    
    @staticmethod
    def generate_key() -> str:
        """Generates a 32-byte (256-bit) key for AES-256."""
        key = AESGCM.generate_key(bit_length=256)
        return base64.urlsafe_b64encode(key).decode()


def load_encrypted_env_var(var_name: str, crypto: CryptoManager) -> str:
    """
    Load and decrypt an environment variable
    
    Args:
        var_name: Name of environment variable (will try both plain and _ENCRYPTED suffix)
        crypto: CryptoManager instance
        
    Returns:
        Decrypted value
    """
    # Try encrypted version first
    encrypted_value = os.getenv(f"{var_name}_ENCRYPTED")
    if encrypted_value:
        return crypto.decrypt(encrypted_value)
    
    # Fall back to plaintext (for development)
    plaintext_value = os.getenv(var_name)
    if plaintext_value:
        if settings.ENVIRONMENT == "production":
            print(f"[WARNING] Using plaintext {var_name} in production!")
        return plaintext_value
    
    raise ValueError(f"Neither {var_name}_ENCRYPTED nor {var_name} found in environment")


# Example usage:
if __name__ == "__main__":
    # Generate a new key
    print("Generating new encryption key...")
    key = CryptoManager.generate_key()
    print(f"ENCRYPTION_KEY={key}")
    print("\nAdd this to your .env file")
    
    # Example encryption
    crypto = CryptoManager(key)
    
    # Encrypt sample API keys
    sample_keys = {
        "RAG_API_KEY": "dev-secret-key",
        "LLM_ROUTER_API_KEY": "dev-secret-key"
    }
    
    print("\n" + "="*60)
    print("Encrypted API Keys (add these to .env):")
    print("="*60)
    
    for key_name, key_value in sample_keys.items():
        encrypted = crypto.encrypt(key_value)
        print(f"{key_name}_ENCRYPTED={encrypted}")
    
    print("\n" + "="*60)
    print("Verification (decryption test):")
    print("="*60)
    
    for key_name, key_value in sample_keys.items():
        encrypted = crypto.encrypt(key_value)
        decrypted = crypto.decrypt(encrypted)
        status = "✓" if decrypted == key_value else "✗"
        print(f"{status} {key_name}: {decrypted}")
