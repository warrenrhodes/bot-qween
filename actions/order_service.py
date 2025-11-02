from typing import Dict
from pyparsing import Any
import requests
import json
import logging

from actions.cart_service import CartService
from config.config import Config
from database.models import UserSession

logger = logging.getLogger(__name__)

class OrderService:
    """Order processing service"""
    
    def __init__(self, cart_service: CartService):
        self.cart_service = cart_service
        logger.info("OrderService initialized")
    
    def submit_order(self, session: UserSession) -> Dict[str, Any]:
        """Submit order to API"""
        logger.info(f"Submitting order for user: {session.user_id}")
        
        # Validate session data
        if not self.validate_order_data(session):
            logger.error("Order validation failed")
            return {"success": False, "error": "Invalid order data"}
        
        # Calculate total
        total = self.cart_service.get_cart_total(session)
        
        # Prepare order data
        order_data = session.to_order_dict(total)
        
        logger.info(f"Order data prepared: {json.dumps(order_data, indent=2)}")
        
        try:
            # Call API
            response = requests.post(
                Config.ORDER_API_URL,
                json=order_data,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            logger.info(f"API response status: {response.status_code}")
            
            if response.status_code == 200:
                logger.info("Order submitted successfully")
                return {
                    "success": True,
                    "order_data": order_data,
                    "response": response.json() if response.text else {}
                }
            else:
                logger.error(f"API error: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "error": f"API error: {response.status_code}"
                }
        
        except requests.exceptions.Timeout:
            logger.error("API request timeout")
            return {"success": False, "error": "Request timeout"}
        except Exception as e:
            logger.error(f"Order submission error: {e}")
            return {"success": False, "error": str(e)}
    
    def validate_order_data(self, session: UserSession) -> bool:
        """Validate order data"""
        logger.debug("Validating order data")
        
        if not session.user_name:
            logger.warning("Missing user name")
            return False
        
        if not session.user_number:
            logger.warning("Missing user number")
            return False
        
        if not session.cart:
            logger.warning("Empty cart")
            return False
        
        if not session.payment_method:
            logger.warning("Missing payment method")
            return False
        
        logger.debug("Order data valid")
        return True
