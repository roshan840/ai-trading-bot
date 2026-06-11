import httpx
import logging
import uuid
from typing import Dict, Any, Optional
from brokers.kotak_neo.auth import KotakNeoAuth
from config.settings import settings

logger = logging.getLogger(__name__)

class KotakNeoOrders:
    def __init__(self, auth: KotakNeoAuth):
        self.auth = auth

    async def place_order(self, 
                          symbol_token: str, 
                          exchange: str, 
                          side: str, 
                          quantity: int, 
                          price: float, 
                          order_type: str = "MKT", 
                          trigger_price: float = 0.0) -> Dict[str, Any]:
        """
        Submits a buy/sell order to Kotak Neo.
        If TRADING_MODE is PAPER, returns a simulated fill order status.
        """
        if settings.TRADING_MODE == "PAPER":
            mock_id = f"MOCK_ORD_{uuid.uuid4().hex[:8].upper()}"
            logger.info(f"[PAPER] Placed order {mock_id} for token {symbol_token}, Side={side}, Qty={quantity}, Price={price}")
            return {
                "status": "SUCCESS",
                "order_id": mock_id,
                "message": "Paper order mock placed successfully"
            }

        try:
            headers = await self.auth.get_headers()
            url = "https://neotradeapi.kotaksecurities.com/v1/orders/place"
            
            # Map standard order types to Kotak Neo parameters
            # LMT -> Limit, MKT -> Market, etc.
            payload = {
                "exchange": exchange,
                "symbolToken": symbol_token,
                "transactionType": "BUY" if side.upper() == "BUY" else "SELL",
                "quantity": quantity,
                "price": price if order_type.upper() == "LMT" else 0.0,
                "orderType": "L" if order_type.upper() == "LMT" else "M", # L=Limit, M=Market
                "product": "MIS",  # Intraday
                "validity": "DAY",
                "triggerPrice": trigger_price if "SL" in order_type.upper() else 0.0
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, headers=headers, json=payload, timeout=10.0)
                if response.status_code == 200:
                    resp_json = response.json()
                    order_id = resp_json.get("data", {}).get("orderId")
                    logger.info(f"LIVE Order placed successfully. OrderID: {order_id}")
                    return {
                        "status": "SUCCESS",
                        "order_id": order_id,
                        "message": "Order placed successfully"
                    }
                else:
                    logger.error(f"Failed to place live order: {response.text}")
                    return {
                        "status": "FAILED",
                        "order_id": None,
                        "message": response.text
                    }
        except Exception as e:
            logger.error(f"Error in place_order: {e}")
            return {
                "status": "FAILED",
                "order_id": None,
                "message": str(e)
            }

    async def modify_order(self, 
                           order_id: str, 
                           quantity: int, 
                           price: float, 
                           order_type: str = "LMT", 
                           trigger_price: float = 0.0) -> bool:
        """Modifies a pending order."""
        if settings.TRADING_MODE == "PAPER":
            logger.info(f"[PAPER] Modified order {order_id} to Qty={quantity}, Price={price}")
            return True

        try:
            headers = await self.auth.get_headers()
            url = "https://neotradeapi.kotaksecurities.com/v1/orders/modify"
            
            payload = {
                "orderId": order_id,
                "quantity": quantity,
                "price": price,
                "orderType": "L" if order_type.upper() == "LMT" else "M",
                "triggerPrice": trigger_price
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, headers=headers, json=payload, timeout=10.0)
                if response.status_code == 200:
                    logger.info(f"LIVE Order {order_id} modified successfully.")
                    return True
                else:
                    logger.error(f"Failed to modify order {order_id}: {response.text}")
                    return False
        except Exception as e:
            logger.error(f"Error in modify_order: {e}")
            return False

    async def cancel_order(self, order_id: str) -> bool:
        """Cancels a pending order."""
        if settings.TRADING_MODE == "PAPER":
            logger.info(f"[PAPER] Cancelled order {order_id}")
            return True

        try:
            headers = await self.auth.get_headers()
            url = f"https://neotradeapi.kotaksecurities.com/v1/orders/cancel/{order_id}"
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, headers=headers, timeout=10.0)
                if response.status_code == 200:
                    logger.info(f"LIVE Order {order_id} cancelled successfully.")
                    return True
                else:
                    logger.error(f"Failed to cancel order {order_id}: {response.text}")
                    return False
        except Exception as e:
            logger.error(f"Error in cancel_order: {e}")
            return False
