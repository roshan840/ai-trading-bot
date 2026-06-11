import httpx
import logging
import pyotp
import time
from typing import Dict, Optional
from config.settings import settings

logger = logging.getLogger(__name__)

class KotakNeoAuth:
    def __init__(self):
        self.consumer_key = settings.KOTAK_NEO_CONSUMER_KEY
        self.consumer_secret = settings.KOTAK_NEO_CONSUMER_SECRET
        self.username = settings.KOTAK_NEO_USERNAME
        self.password = settings.KOTAK_NEO_PASSWORD
        self.mpin = settings.KOTAK_NEO_PIN
        self.totp_secret = settings.KOTAK_NEO_TOTP_SECRET
        
        self.access_token: Optional[str] = None
        self.token_expiry: float = 0.0

    def generate_totp(self) -> str:
        """Generates 2FA TOTP code if TOTP secret is configured."""
        if not self.totp_secret or self.totp_secret == "your_totp_secret":
            logger.warning("TOTP Secret not configured. Falling back to MPIN if available.")
            return ""
        try:
            totp = pyotp.TOTP(self.totp_secret)
            return totp.now()
        except Exception as e:
            logger.error(f"Error generating TOTP: {e}")
            return ""

    async def login(self) -> bool:
        """
        Authenticates with Kotak Neo API.
        If TRADING_MODE is PAPER, returns true with mock tokens.
        """
        if settings.TRADING_MODE == "PAPER":
            logger.info("TRADING_MODE is PAPER. Using Mock Authentication for Kotak Neo.")
            self.access_token = "mock_paper_access_token_12345"
            self.token_expiry = time.time() + 86400  # 24 hours
            return True

        # Live authentication logic
        try:
            # 1. Get bearer token using consumer key and secret (OAuth 2.0 Client Credentials or similar)
            # Standard Kotak Neo NeoTrade API login flow
            auth_url = "https://neotradeapi.kotaksecurities.com/oauth2/token"
            headers = {
                "Content-Type": "application/x-www-form-urlencoded"
            }
            data = {
                "grant_type": "client_credentials"
            }
            
            # Note: Kotak Neo uses basic auth header with base64 encoded consumer key and secret
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    auth_url,
                    headers=headers,
                    data=data,
                    auth=(self.consumer_key, self.consumer_secret),
                    timeout=10.0
                )
                
                if response.status_code != 200:
                    logger.error(f"Failed to fetch client credentials token: {response.text}")
                    return False
                
                resp_json = response.json()
                app_token = resp_json.get("access_token")
                
                # 2. Login user session using username, password, and MPIN/TOTP
                login_url = "https://neotradeapi.kotaksecurities.com/v1/user/login"
                login_headers = {
                    "Authorization": f"Bearer {app_token}",
                    "Content-Type": "application/json"
                }
                
                totp_code = self.generate_totp()
                login_data = {
                    "username": self.username,
                    "password": self.password,
                    "mpin": self.mpin if not totp_code else None,
                    "totp": totp_code if totp_code else None
                }
                
                # Clean None values
                login_data = {k: v for k, v in login_data.items() if v is not None}
                
                response = await client.post(
                    login_url,
                    headers=login_headers,
                    json=login_data,
                    timeout=10.0
                )
                
                if response.status_code != 200:
                    logger.error(f"User login failed: {response.text}")
                    return False
                    
                login_resp = response.json()
                self.access_token = login_resp.get("data", {}).get("token")
                self.token_expiry = time.time() + 7200  # Expires in 2 hours
                
                logger.info("Kotak Neo LIVE Authentication successful.")
                return True
                
        except Exception as e:
            logger.error(f"Exception during Kotak Neo auth: {e}")
            return False

    async def get_headers(self) -> Dict[str, str]:
        """Returns the authorization headers for Kotak Neo API requests."""
        if not self.access_token or time.time() >= self.token_expiry:
            success = await self.login()
            if not success:
                raise Exception("Failed to refresh Kotak Neo access token")
                
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
            "consumerKey": self.consumer_key
        }
