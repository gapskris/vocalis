"""
Cryptography utilities for Vocalis
Handles encryption/decryption of sensitive data like API keys
"""

import os
from cryptography.fernet import Fernet
from loguru import logger
from typing import Optional


class CryptoManager:
    """Manages encryption and decryption of sensitive data"""
    
    def __init__(self, encryption_key: Optional[str] = None):
        """
        Initialize crypto manager with encryption key
        
        Args:
            encryption_key: Base64-encoded Fernet key. If None, loads from ENCRYPTION_KEY env var
        """
        key = encryption_key or os.getenv("ENCRYPTION_KEY")
        
        if not key:
            raise ValueError(
                "ENCRYPTION_KEY environment variable not set. "
                "Generate one using: python scripts/generate_encryption_key.py"
            )
        
        try:
            self.cipher = Fernet(key.encode() if isinstance(key, str) else key)
        except Exception as e:
            raise ValueError(f"Invalid encryption key: {e}")
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt a plaintext string
        
        Args:
            plaintext: String to encrypt
            
        Returns:
            Base64-encoded encrypted string
        """
        if not plaintext:
            raise ValueError("Cannot encrypt empty string")
        
        encrypted_bytes = self.cipher.encrypt(plaintext.encode())
        return encrypted_bytes.decode()
    
    def decrypt(self, ciphertext: str) -> str:
        """
        Decrypt an encrypted string
        
        Args:
            ciphertext: Base64-encoded encrypted string
            
        Returns:
            Decrypted plaintext string
        """
        if not ciphertext:
            raise ValueError("Cannot decrypt empty string")
        
        try:
            decrypted_bytes = self.cipher.decrypt(ciphertext.encode())
            return decrypted_bytes.decode()
        except Exception as e:
            raise ValueError(f"Decryption failed: {e}")
    
    @staticmethod
    def generate_key() -> str:
        """
        Generate a new Fernet encryption key
        
        Returns:
            Base64-encoded encryption key
        """
        return Fernet.generate_key().decode()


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
        if os.getenv("ENVIRONMENT") == "production":
            logger.warning(f"[WARNING] Using plaintext {var_name} in production!")
        return plaintext_value
    
    raise ValueError(f"Neither {var_name}_ENCRYPTED nor {var_name} found in environment")


# Example usage:
if __name__ == "__main__":
    # Generate a new key
    logger.info("Generating new encryption key...")
    key = CryptoManager.generate_key()
    logger.info(f"ENCRYPTION_KEY={key}")
    logger.info("\nAdd this to your .env file")
    
    # Example encryption
    crypto = CryptoManager(key)
    
    # Encrypt sample API keys
    sample_keys = {
        "RAG_API_KEY": "dev-secret-key",
        "LLM_ROUTER_API_KEY": "dev-secret-key"
    }
    
    logger.info("\n" + "="*60)
    logger.info("Encrypted API Keys (add these to .env):")
    logger.info("="*60)
    
    for key_name, key_value in sample_keys.items():
        encrypted = crypto.encrypt(key_value)
        logger.info(f"{key_name}_ENCRYPTED={encrypted}")
    
    logger.info("\n" + "="*60)
    logger.info("Verification (decryption test):")
    logger.info("="*60)
    
    for key_name, key_value in sample_keys.items():
        encrypted = crypto.encrypt(key_value)
        decrypted = crypto.decrypt(encrypted)
        status = "✓" if decrypted == key_value else "✗"
        logger.info(f"{status} {key_name}: {decrypted}")
