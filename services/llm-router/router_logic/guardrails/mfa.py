from typing import Tuple, Optional
from loguru import logger

class MockMFA:
    """
    Financial Phase: Mock Multi-Factor Authentication Handler.
    In a real-world scenario, this would integrate with Twilio, Duo, or an internal IAM.
    """
    
    VALID_TOKENS = ["MFA-123-456", "MFA-777-EXPERT"] # For testing
    
    @classmethod
    def verify_token(cls, token: Optional[str]) -> Tuple[bool, str]:
        """
        Verifies if the provided MFA token is valid.
        Returns: (is_valid, error_message)
        """
        if not token:
            return False, "MFA_REQUIRED: No token provided for sensitive transaction."
            
        if token in cls.VALID_TOKENS:
            logger.info(f"🛡️ [MFA] Token {token[:7]}... verified successfully.")
            return True, ""
            
        logger.warning(f"🛡️ [MFA] Invalid token attempt: {token}")
        return False, "MFA_INVALID: The provided Multi-Factor token is incorrect or expired."

    @classmethod
    def generate_challenge(cls) -> dict:
        """Simulates generating a challenge for the frontend."""
        return {
            "mfa_required": True,
            "challenge_type": "TOTP",
            "message": "A security code is required to process this financial transaction.",
            "challenge_id": "mfa_ch_999"
        }
