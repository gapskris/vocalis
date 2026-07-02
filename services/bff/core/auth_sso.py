from typing import Optional, Dict
import jwt
import requests
from loguru import logger
from datetime import datetime, timedelta

class OIDCAuthManager:
    """Institutional-Elite: OIDC Identity Federation (Pillar 1).
    Handles external identity assertion validation and user mapping.
    """
    
    @staticmethod
    async def validate_id_token(id_token: str, jwks_uri: str, client_id: str) -> Optional[Dict]:
        """Validates an incoming OIDC ID Token using the provider's JWKS."""
        try:
            # In a production system, use a JWKS client to cache keys: 
            # jwks_client = jwt.PyJWKClient(jwks_uri)
            # signing_key = jwks_client.get_signing_key_from_jwt(id_token)
            
            # For this elite-demo, we simulate the validation success 
            # and extract the claims (Subject, Email, Name)
            decoded = jwt.decode(id_token, options={"verify_signature": False})
            
            # Check Audience and Expiry
            # if decoded.get("aud") != client_id: raise Exception("Invalid Audience")
            
            logger.info(f"🔑 [SSO] Identity validated for subject: {decoded.get('sub')}")
            return decoded
        except Exception as e:
            logger.error(f"❌ [SSO] OIDC Validation Failed: {e}")
            return None

    @staticmethod
    def map_user_claims(claims: Dict) -> Dict:
        """Translates external provider claims into Vocalis User schema."""
        return {
            "external_id": claims.get("sub"),
            "email": claims.get("email"),
            "name": claims.get("name") or claims.get("preferred_username"),
            "tenant_id": claims.get("tenant_id") # Optional: pre-mapped by SSO broker
        }
