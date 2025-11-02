import difflib
import logging
from typing import Any, Dict, List, Optional, Set

from actions.cart_service import CartService
from actions.order_service import OrderService
from actions.response_generator import ResponseGenerator
from config.config import Config
from database.database import Database
from database.models import UserSession

logger = logging.getLogger(__name__)


class IntentHandler:
    """Handle different user intents"""

    def __init__(
        self,
        database: Database,
        cart_service: CartService,
        order_service: OrderService,
        response_generator: ResponseGenerator,
    ):
        self.db = database
        self.cart_service = cart_service
        self.order_service = order_service
        self.response_gen = response_generator
        logger.info("IntentHandler initialized")

    def handle(
        self, intent: str, entities: Dict, session: UserSession, message: str
    ) -> str:
        """Route to appropriate intent handler"""
        logger.info(f"Handling intent: {intent}")

        # Special handling for deny intent when user has items in cart
        if (
            intent == "deny"
            and session.cart
            and session.state in ["BROWSING", "INITIAL"]
        ):
            # User is saying "no" after adding items, transition to checkout
            session.state = "AWAITING_PHONE"
            return "Great! Let's get your contact information. What's your phone number for order confirmation and delivery updates?"

        handlers = {
            "greeting": self.handle_greeting,
            "search_menu": self.handle_search_menu,
            "add_to_cart": self.handle_add_to_cart,
            "view_cart": self.handle_view_cart,
            "checkout": self.handle_checkout,
            "modify_order": self.handle_modify_order,
            "complaint": self.handle_complaint,
            "general_question": self.handle_general_question,
        }

        handler = handlers.get(intent, self.handle_general_question)
        return handler(entities, session, message)

    def handle_greeting(
        self, entities: Dict, session: UserSession, message: str
    ) -> str:
        logger.info("Handling greeting")
        session.state = "BROWSING"

        data = {
            "restaurant_count": len(self.db.get_all_restaurants()),
            "available_cuisines": list(
                {
                    cuisine
                    for rest in self.db.get_all_restaurants().values()
                    for cuisine in rest.get("cuisineType", [])
                }
            ),
        }

        return self.response_gen.generate_response(
            "greeting", data, message, session.state
        )

    def handle_search_menu(
        self, entities: Dict, session: UserSession, message: str
    ) -> str:
        logger.info(f"Handling menu search with entities: {entities}")

        # Extract filter parameters
        filters = {}
        if (
            entities.get("dietary_preference")
            and "vegetarian" in entities["dietary_preference"].lower()
        ):
            filters["vegetarian"] = True

        if entities.get("price_range"):
            if isinstance(entities["price_range"], dict):
                filters["max_price"] = entities["price_range"].get("max")
            elif isinstance(entities["price_range"], (int, float)):
                filters["max_price"] = entities["price_range"]

        if entities.get("food_name"):
            filters["food_name"] = entities["food_name"]

        if entities.get("cuisine_type"):
            filters["cuisine"] = entities["cuisine_type"]

        # Search items
        items = self.db.search_menu_items(**filters)

        data = {
            "items": items[:10],  # Limit to 10 items
            "total_found": len(items),
            "filters_applied": filters,
        }

        return self.response_gen.generate_response("search_menu", data, message)

    def handle_add_to_cart(
        self, entities: Dict, session: UserSession, message: str
    ) -> str:
        logger.info(f"Handling add to cart with entities: {entities}")

        # Check if user is done adding items ("No" response)
        if message.lower() in {"no", "non", "that's all", "done"}:
            session.state = "AWAITING_PHONE"
            return "Great! Let's get your contact information. What's your phone number for order confirmation and delivery updates?"

        # Need to identify item from context or search
        food_name = entities.get("food_name", "")
        quantity = entities.get("quantity", 1)

        if not food_name:
            return self.response_gen.generate_response(
                "ask_item_selection", {}, message, session.state
            )

        # Search for the item
        items = self.db.search_menu_items(food_name=food_name)

        if not items:
            return self.response_gen.generate_response(
                "item_not_found", {"food_name": food_name}, message, session.state
            )

        if len(items) > 1:
            # Multiple matches - ask for clarification
            data = {"items": items, "food_name": food_name}
            return self.response_gen.generate_response(
                "multiple_matches", data, message, session.state
            )

        # Add to cart
        item = items[0]
        success = self.cart_service.add_to_cart(
            session, item["restaurant_id"], item["item_id"], quantity
        )

        if not success:
            return self.response_gen.generate_response(
                "add_to_cart_failed", {"item_name": food_name}, message, session.state
            )
        cart_total = self.cart_service.get_cart_total(session)
        data = {
            "item": item,
            "quantity": quantity,
            "cart_total": cart_total,
            "cart_size": len(session.cart),
        }
        return self.response_gen.generate_response(
            "add_to_cart_success", data, message, session.state
        )

    def handle_view_cart(
        self, entities: Dict, session: UserSession, message: str
    ) -> str:
        logger.info("Handling view cart")

        if not session.cart:
            return "Your cart is empty! Would you like to see our menu?"

        cart_total = self.cart_service.get_cart_total(session)
        data = {
            "cart": [
                {
                    "restaurant_name": rc.restaurant_name,
                    "items": [
                        {"name": item.food_name, "quantity": item.quantity}
                        for item in rc.menu_items
                    ],
                }
                for rc in session.cart
            ],
            "total": cart_total,
        }

        return self.response_gen.generate_response("view_cart", data, message)

    def handle_checkout(
        self, entities: Dict, session: UserSession, message: str
    ) -> str:
        logger.info(f"Handling checkout, current state: {session.state}")

        if not session.cart:
            return self.response_gen.generate_response(
                "empty_cart_checkout", {}, message, session.state
            )

        # Streamlined checkout flow
        if session.state == "BROWSING":
            session.state = "AWAITING_PHONE"
            return self.response_gen.generate_response(
                "ask_phone", {}, message, session.state
            )

        elif session.state == "AWAITING_PHONE":
            # Check if user is refusing to provide phone number
            if message.lower() in {
                "no",
                "nope",
                "non",
                "refuse",
                "don't want",
                "not giving",
            }:
                session.state = "BROWSING"  # Reset to browsing state
                return self.response_gen.generate_response(
                    "phone_refusal", {}, message, session.state
                )

            # Check if user is asking why phone number is needed
            if any(
                word in message.lower()
                for word in ["why", "important", "necessary", "need"]
            ):
                return self.response_gen.generate_response(
                    "phone_explanation", {}, message, session.state
                )

            session.user_number = message.strip()
            session.state = "AWAITING_ADDRESS"
            return self.response_gen.generate_response(
                "ask_address", {}, message, session.state
            )

        elif session.state == "AWAITING_ADDRESS":
            session.delivery_address = message.strip()
            session.state = "AWAITING_PAYMENT_METHOD"
            data = {"payment_methods": Config.PAYMENT_METHODS}
            return self.response_gen.generate_response(
                "ask_payment_method", data, message
            )

        elif session.state == "AWAITING_PAYMENT_METHOD":
            # Extract payment method
            msg_lower = message.lower()
            if "mtn" in msg_lower:
                session.payment_method = "MTN Mobile Money"
            elif "orange" in msg_lower:
                session.payment_method = "Orange Money"
            else:
                return "Please choose either MTN Mobile Money or Orange Money."

            session.state = "AWAITING_PAYMENT_NUMBER"
            return f"Please provide your {session.payment_method} phone number:"

        elif session.state == "AWAITING_PAYMENT_NUMBER":
            session.payment_number = message
            session.state = "CONFIRMING_ORDER"

            # Show order summary
            cart_total = self.cart_service.get_cart_total(session)
            data = {
                "user_name": session.user_name,
                "user_number": session.user_number,
                "delivery_address": session.delivery_address,
                "payment_method": session.payment_method,
                "payment_number": session.payment_number,
                "cart": session.cart,
                "total": cart_total,
            }
            return self.response_gen.generate_response("confirm_order", data, message)

        elif session.state == "CONFIRMING_ORDER":
            if any(
                word in message.lower()
                for word in ["yes", "confirm", "ok", "correct", "proceed"]
            ):
                # Submit order
                result = self.order_service.submit_order(session)

                if result["success"]:
                    # Clear cart after successful order
                    self.cart_service.clear_cart(session)
                    session.state = "ORDER_COMPLETED"

                    data = {
                        "order_data": result["order_data"],
                        "total": result["order_data"]["totalPrice"],
                    }
                    return self.response_gen.generate_response(
                        "order_success", data, message
                    )
                else:
                    session.state = "BROWSING"
                    return f"Sorry, there was an error processing your order: {result.get('error')}. Please try again."
            else:
                session.state = "BROWSING"
                return "Order cancelled. Your cart is still saved. Let me know when you're ready to checkout!"

        return "Let's proceed with checkout. What's your name?"

    def handle_modify_order(
        self, entities: Dict, session: UserSession, message: str
    ) -> str:
        logger.info("Handling modify order")

        # Check if they want to remove something
        if any(word in message.lower() for word in ["remove", "delete", "cancel"]):
            food_name = entities.get("food_name", "")
            if not food_name:
                return "What would you like to remove from your cart?"

            # Search in cart
            for rest_cart in session.cart:
                for item in rest_cart.menu_items:
                    if food_name.lower() in item.food_name.lower():
                        self.cart_service.remove_from_cart(
                            session, rest_cart.restaurant_id, item.menu_item_id
                        )
                        return f"✅ Removed {item.food_name} from your cart."

            return f"I couldn't find '{food_name}' in your cart."
        return "Would you like to add or remove items from your cart?"

    def handle_complaint(
        self, entities: Dict, session: UserSession, message: str
    ) -> str:
        logger.warning(f"Complaint received from user {session.user_id}: {message}")

        data = {
            "complaint": message,
            "support_info": "Our support team will contact you shortly",
        }

        # In production, this would escalate to human support (Zendesk/Intercom)
        return self.response_gen.generate_response("complaint", data, message)

    def handle_general_question(
        self, entities: Dict, session: UserSession, message: str
    ) -> str:
        logger.info("Handling general question")

        # Normalize message
        msg_lower = message.lower().strip()

        # Get all available cuisines from the database
        available_cuisines: Set[str] = set()
        for rest in self.db.get_all_restaurants().values():
            available_cuisines.update(rest.get("cuisineType", []))

        # Use fuzzy matcher to detect requested cuisine robustly (handles partials/typos)
        requested_cuisine = self._fuzzy_match_cuisine(msg_lower, available_cuisines)

        if requested_cuisine:
            # Search for items by foodType (not restaurant cuisine)
            food_type = requested_cuisine
            # For cuisine searches, include unavailable items for browsing
            items = self._search_menu_items_by_food_type(food_type)

            if items:
                data = {
                    "cuisine_type": requested_cuisine,
                    "items": items,
                    "total_found": len(items),
                }
                return self.response_gen.generate_response(
                    "cuisine_search", data, message, session.state
                )
            else:
                return self.response_gen.generate_response(
                    "no_cuisine_items",
                    {"cuisine_type": requested_cuisine},
                    message,
                    session.state,
                )

        data = {
            "question": message,
            "available_actions": ["browse menu", "view cart", "checkout", "get help"],
        }

        return self.response_gen.generate_response(
            "general_question", data, message, session.state
        )

    def _fuzzy_match_cuisine(self, msg: str, cuisines: Set[str]) -> Optional[str]:
        """
        Return the best matching cuisine from cuisines for the input msg using fuzzy
        matching (SequenceMatcher) and token-level matching. This avoids brittle
        startswith/replace rules and handles short/partial inputs like "camer".
        """
        if not msg or not cuisines:
            return None

        best: Optional[str] = None
        best_score: float = 0.0

        for cuisine in cuisines:
            c_lower = cuisine.lower()

            # Full-string similarity
            score_full = difflib.SequenceMatcher(None, msg, c_lower).ratio()

            # Token-level similarity: compare each token in the message to the cuisine
            tokens = [t for t in msg.split() if t]
            token_scores = (
                [
                    difflib.SequenceMatcher(None, token, c_lower).ratio()
                    for token in tokens
                ]
                if tokens
                else [0.0]
            )
            score_token = max(token_scores) if token_scores else 0.0

            # Consider substring presence as a strong signal (user typed partial)
            score_substring = 0.0
            if c_lower in msg or msg in c_lower:
                score_substring = 0.85

            score = max(score_full, score_token, score_substring)

            if score > best_score:
                best_score = score
                best = cuisine

        # Threshold tuned to accept reasonable partials/typos but avoid false positives
        if best_score >= 0.50:
            logger.info(
                f"Fuzzy cuisine match: '{best}' (score={best_score:.2f}) for msg='{msg}'"
            )
            return best

        logger.info(
            f"No good fuzzy match found for '{msg}' (best_score={best_score:.2f})"
        )
        return None

    def _search_menu_items_by_food_type(self, food_type: str) -> List[Dict[str, Any]]:
        """Search menu items by foodType with enhanced fuzzy matching"""
        logger.info(f"Searching items by food type: {food_type}")
        results = []

        # Normalize the search term
        search_term = food_type.lower().strip()

        # Get all available food types from the database
        all_food_types = set()
        for rest in self.db.get_all_restaurants().values():
            for item in rest.get("menuItems", {}).values():
                if "foodType" in item:
                    all_food_types.add(item["foodType"].lower())
                if "name" in item:
                    all_food_types.add(item["name"].lower())

        # Find best matching food type using fuzzy matching
        best_match = None
        best_score = 0

        for ft in all_food_types:
            # Use token set ratio to handle partial matches and word ordering
            score = difflib.SequenceMatcher(None, search_term, ft).ratio()

            # Also check if search term is substring of food type
            if search_term in ft:
                score = max(score, 0.8)  # Boost score for substring matches

            if score > best_score:
                best_score = score
                best_match = ft

        # Use threshold of 0.6 for fuzzy matching
        if best_score >= 0.6:
            for rest_id, restaurant in self.db.get_all_restaurants().items():
                for item_id, item in restaurant.get("menuItems", {}).items():
                    item_food_type = item.get("foodType", "").lower()
                    item_name = item.get("name", "").lower()

                    # Match against both food type and item name
                    if (
                        item_food_type == best_match
                        or item_name == best_match
                        or search_term in item_food_type
                        or search_term in item_name
                    ):
                        results.append(
                            {
                                "restaurant_id": rest_id,
                                "restaurant_name": restaurant["brandName"],
                                "item_id": item_id,
                                "item": item,
                                "match_score": best_score,
                            }
                        )

        # Sort results by match score
        results.sort(key=lambda x: x["match_score"], reverse=True)
        logger.info(f"Found {len(results)} items matching food type")
        return results
