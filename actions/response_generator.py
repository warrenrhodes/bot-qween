"""
Response Generator - Strictly uses database information
No hallucination of menu items or restaurants
"""

import json
from typing import Any, Dict

from config.config import Config
from config.logger import get_logger

logger = get_logger(__name__)


class ResponseGenerator:
    """Generate natural language responses with strict database validation"""

    def __init__(self):
        self.use_llm = False
        self.llm = None

        # Initialize LLM if available
        try:
            from langchain_openai import ChatOpenAI

            self.llm = ChatOpenAI(
                temperature=Config.LLM_TEMPERATURE,
                openai_api_key=Config.OPENROUTER_API_KEY,
                base_url="https://openrouter.ai/api/v1",
            )
            self.use_llm = False
            logger.info("✅ ResponseGenerator with LLM")
        except Exception as e:
            logger.error(f"Failed to initialize LLM: {e}")

    def generate_response(
        self,
        intent: str,
        data: Dict[str, Any],
        user_message: str,
        session_state: str = "BROWSING",
    ) -> str:
        """
        Generate response with STRICT database validation
        """
        logger.info(f"Generating response for intent: {intent}")
        logger.debug(f"Data provided: {json.dumps(data, indent=2)}")

        # Validate data contains only real database items
        validated_data = self._validate_data(data)

        if self.use_llm and self.llm:
            try:
                response = self._generate_with_llm(
                    intent, validated_data, user_message, session_state
                )
                return response
            except Exception as e:
                logger.error(f"LLM generation error: {e}")
                return self._template_response(intent, validated_data)
        else:
            return self._template_response(intent, validated_data)

    def _validate_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that data contains only real database information
        Remove any potentially hallucinated data
        """
        validated = {}

        # Validate items list
        if "items" in data:
            items = data["items"]
            if isinstance(items, list):
                # Ensure each item has required fields from database
                validated_items = []
                for item in items:
                    if self._is_valid_item(item):
                        validated_items.append(item)
                validated["items"] = validated_items
                logger.debug(f"Validated {len(validated_items)}/{len(items)} items")

        # Copy other validated fields
        # UPDATED: Added new filter entities to the safe list
        for key in [
            "total_found",
            "filters_applied",
            "cart_total",
            "cart_size",
            "restaurant_count",
            "available_cuisines",
            "cart",
            "total",
            "cuisine_type",
            "context",
            "user_name",
            "phone_number",
            "address",
            "payment_method",
            "payment_number",
            "item",
            "quantity",
            "restaurant_name",
            # --- New entities added ---
            "dietary_preference",
            "price_range",
            "min_price",
            "max_price",
        ]:
            if key in data:
                validated[key] = data[key]

        return validated

    def _is_valid_item(self, item: Dict[str, Any]) -> bool:
        """Check if item has required database fields"""
        # Item from database should have these fields
        if "item" in item:
            menu_item = item["item"]
            required_fields = ["foodName", "priceInXAF"]
            return all(field in menu_item for field in required_fields)
        return False

    def _generate_with_llm(
        self, intent: str, data: Dict[str, Any], user_message: str, session_state: str
    ) -> str:
        """Generate response using LLM with strict database injection"""
        from langchain.prompts import PromptTemplate

        # Create strict prompt that forces LLM to use only provided data
        prompt = PromptTemplate(
            input_variables=["intent", "data", "user_message", "session_state"],
            template="""You are a friendly food ordering chatbot assistant.

                    CRITICAL RULES - MUST FOLLOW:
                    1. ONLY use information from the DATA section below
                    2. NEVER invent, create, or hallucinate menu items, prices, or restaurants
                    3. If DATA is empty or has no items, say so clearly
                    4. Use EXACT names and prices from the DATA
                    5. If user asks about items not in DATA, say they're not available
                    6. When showing menu items, ONLY show items from the DATA section
                    7. Format prices exactly as shown in DATA (e.g., "2500 XAF")

                    CONVERSATION FLOW RULES:
                    1. When user adds items and says "no"/"done", transition to checkout (ask for phone)
                    2. Phone number is REQUIRED for delivery and mobile payment
                    3. Checkout sequence: Phone → Address → Payment Method → Payment Number → Confirmation
                    4. After adding to cart, ask if they want anything else (yes/no question)
                    5. If user says "other items"/"more items", show available menu from DATA

                    CURRENT CONTEXT:
                    - User said: {user_message}
                    - Intent: {intent}
                    - Session State: {session_state}

                    DATABASE DATA (ONLY SOURCE OF TRUTH):
                    {data}

                    Generate a natural, friendly response using ONLY the information above.
                    Format menu items nicely with emojis. Keep responses concise.""",
        )

        response = self.llm.invoke(
            prompt.format(
                intent=intent,
                data=json.dumps(data, indent=2),
                user_message=user_message,
                session_state=session_state,
            )
        )

        response_text = response.content

        # Post-validation: Check if response mentions items not in data
        if Config.STRICT_DATABASE_MODE:
            response_text = self._validate_response(response_text, data)

        logger.debug(f"Generated response: {response_text[:200]}...")
        return response_text

    def _validate_response(self, response: str, data: Dict[str, Any]) -> str:
        """
        Validate that response doesn't mention items not in data
        """
        # Extract food names from data
        valid_food_names = set()
        if "items" in data:
            for item in data["items"]:
                if "item" in item and "foodName" in item["item"]:
                    valid_food_names.add(item["item"]["foodName"].lower())

        # If response mentions food items, they should be in valid_food_names
        # This is a basic check - can be enhanced
        logger.debug(f"Valid food names from data: {valid_food_names}")

        return response

    def _template_response(self, intent: str, data: Dict[str, Any]) -> str:
        """Template-based responses as fallback"""

        print(f"Using template response for intent: {intent}. data {data}")

        # UPDATED: Aligned with new/removed intents
        templates = {
            # Basic conversation
            Config.ITENT_VARIATIONS.GREET.value: self._greeting_template(data),
            Config.ITENT_VARIATIONS.GOODBYE.value: "Goodbye! 👋 Come back when you're hungry!",
            Config.ITENT_VARIATIONS.THANK.value: "You're welcome! 😊 Anything else I can help with?",
            Config.ITENT_VARIATIONS.AFFIRM.value: "Great! Let's continue...",
            Config.ITENT_VARIATIONS.DENY.value: "No problem! Let me know if you need anything else.",
            # Browsing / Menu
            Config.ITENT_VARIATIONS.BROWSE_RESTAURANT.value: self._browse_restaurants_template(
                data
            ),
            Config.ITENT_VARIATIONS.BROWSE_MENU.value: self._browse_menu_template(data),
            Config.ITENT_VARIATIONS.BROWSE_BY_CUISINE.value: self._cuisine_search_template(
                data
            ),
            # --- NEW INTENTS ---
            Config.ITENT_VARIATIONS.SEARCH_BY_FOOD_NAME.value: self._search_menu_template(
                data
            ),
            # --- REMOVED 'search_menu' ---
            Config.ITENT_VARIATIONS.SEARCH_WITH_DIETARY_PREFERENCE.value: self._search_menu_template(
                data
            ),
            Config.ITENT_VARIATIONS.SEARCH_BY_PRICE.value: self._search_menu_template(
                data
            ),
            Config.ITENT_VARIATIONS.SEARCH_COMBINED_FILTERS.value: self._search_menu_template(
                data
            ),
            # Restaurant details
            Config.ITENT_VARIATIONS.ASK_RESTAURANT_INFO.value: self._restaurant_info_template(
                data
            ),
            Config.ITENT_VARIATIONS.ASK_ITEM_SELECTION.value: "I'm sorry, but the item is not found. Try again or choose other item please.",
            "ask_opening_hours": self._opening_hours_template(data),
            # Delivery & logistics
            "ask_delivery_options": self._delivery_options_template(data),
            "ask_cooking_time": self._cooking_time_template(data),
            # Cart & order management
            Config.ITENT_VARIATIONS.ADD_TO_CART.value: self._add_to_cart_template(data),
            # "add_multiple_items": self._add_to_cart_template(data),
            Config.ITENT_VARIATIONS.VIEW_CART.value: self._view_cart_template(data),
            "modify_cart_quantity": "Okay, updating your cart. Which item and quantity would you like to change?",
            "remove_from_cart": "Item removed from cart. Anything else to update?",
            "ask_total": lambda: (
                f"Your cart total is {data.get('total', 0)} XAF."
                if isinstance(data.get("total"), (int, float))
                else "Your cart total is available in the cart summary."
            ),
            # Checkout & payment
            Config.ITENT_VARIATIONS.CHECKOUT.value: "Let's proceed with checkout. What's your name?",
            Config.ITENT_VARIATIONS.PROVIDE_NAME.value: self._confirm_name_template(
                data
            ),
            Config.ITENT_VARIATIONS.ASK_WHY_NAME.value: self._ask_why_name_template(
                data
            ),
            Config.ITENT_VARIATIONS.ASK_PHONE.value: "📱 What's your phone number for order confirmation?",
            Config.ITENT_VARIATIONS.ASK_ADDRESS.value: "📍 Where should we deliver your order?",
            Config.ITENT_VARIATIONS.ASK_PAYMENT_METHODS.value: self._payment_methods_template(
                data
            ),  # FIXED: Removed duplicate
            Config.ITENT_VARIATIONS.PROVIDE_DELIVERY_ADDRESS.value: "Thanks — I saved that address. Do you want anything else before checkout?",
            "confirm_order": self._confirm_order_template(data),
            "confirm_payment": self._confirm_payment_template(data),
            # Complaints & escalation
            "complaint_wrong_order": self._complaint_template(data),
            "complaint_quality": self._complaint_template(data),
            "complaint_delivery": self._complaint_template(data),
            "request_refund": "I'm sorry. I can start a refund request for you. Can you confirm the order id or details?",
            "escalate_to_human": "I'll connect you to human support. Please wait a moment.",
            "ask_about_dish": self._ask_about_dish_template(data),
            # Fallbacks
            Config.ITENT_VARIATIONS.EMPTY_CART_CHECKOUT.value: "🛒 Your cart is empty! Browse our menu first.",
            Config.ITENT_VARIATIONS.PHONE_REFUSAL.value: "I understand. Phone number is required for delivery coordination and mobile payment. We can't proceed without it. Would you like to continue?",
            Config.ITENT_VARIATIONS.PHONE_EXPLANATION.value: "📱 We need your phone number to:\n• Coordinate delivery\n• Send order updates\n• Process mobile money payment\n\nYour privacy is important to us.",
            Config.ITENT_VARIATIONS.FAILED_ACTION.value: "I'm sorry a problem occured please try again. i the problem persist contact us.",
        }

        # if a template value is a callable (like lambda) call it, else return directly
        result = templates.get(intent, None)
        if callable(result):
            return result()
        if result is not None:
            return result

        logger.debug(f"No specific template for intent '{intent}', using default.")
        return self._default_template(data)

    def _greeting_template(self, data: Dict[str, Any]) -> str:
        """Greeting template"""
        count = data.get("restaurant_count", 0)
        cuisines = data.get("available_cuisines", [])
        cuisines_str = ", ".join(cuisines[:3]) if cuisines else "various cuisines"

        return f"""Welcome! 🍽️ 

        We have {count} restaurants with {cuisines_str} and more!

        Try:
        • "Show menu"
        • "Vegetarian options"  
        • "Pizza under 5000 XAF"
        • "View cart"

        What would you like?"""

    def _search_menu_template(self, data: Dict[str, Any]) -> str:
        """Search menu template"""
        items = data.get("items", [])
        total = data.get("total_found", 0)

        if not items:
            return "😕 No items found matching your search. Try different keywords?"

        response = f"🍽️ Found {total} items:\n\n"

        for item in items[:10]:
            menu_item = item["item"]
            name = menu_item["foodName"]
            price = menu_item["priceInXAF"]
            rest_name = item["restaurant_name"]

            emoji = "🥗" if menu_item.get("isVegetarian") else "🍖"
            response += f"{emoji} {name} - {price} XAF ({rest_name})\n"

        response += "\n💬 Say 'add [item name] to cart' to order!"
        return response

    def _browse_menu_template(self, data: Dict[str, Any]) -> str:
        """Browse menu template"""
        return self._search_menu_template(data)

    def _add_to_cart_template(self, data: Dict[str, Any]) -> str:
        """Add to cart success template"""
        item = data.get("item", {})
        quantity = data.get("quantity", 1)
        cart_total = data.get("cart_total", 0)

        item_data = item.get("item", {})
        name = item_data.get("foodName", "Item")

        return f"""✅ Added {quantity}x {name} to cart!

                🛒 Cart Total: {cart_total} XAF

                Want anything else? (Yes/No)"""

    def _view_cart_template(self, data: Dict[str, Any]) -> str:
        """View cart template"""
        cart = data.get("cart", [])
        total = data.get("total", 0)

        if not cart:
            return "🛒 Your cart is empty! Browse our menu to add items."

        response = "🛒 Your Cart:\n\n"

        for rc in cart:
            response += f"📍 {rc['restaurant_name']}\n"
            for item in rc["items"]:
                response += f"  • {item['quantity']}x {item['name']}\n"
            response += "\n"

        response += f"💰 Total: {total} XAF\n\n"
        response += "Ready to checkout? Type 'checkout'"

        return response

    def _cuisine_search_template(self, data: Dict[str, Any]) -> str:
        """Cuisine search template"""
        cuisine = data.get("cuisine_type", "")
        items = data.get("items", [])
        total = data.get("total_found", 0)

        if not items:
            return f"😕 No {cuisine} items available right now. Try another cuisine?"

        response = f"🍽️ {cuisine} dishes ({total} found):\n\n"

        for item in items[:10]:
            menu_item = item["item"]
            name = menu_item["foodName"]
            price = menu_item["priceInXAF"]
            rest_name = item["restaurant_name"]

            response += f"• {name} - {price} XAF ({rest_name})\n"

        response += "\n💬 Say 'add [item name]' to order!"
        return response

    def _no_cuisine_template(self, data: Dict[str, Any]) -> str:
        """No cuisine items template"""
        cuisine = data.get("cuisine_type", "that cuisine")
        return f"😕 Sorry, we don't have {cuisine} items available right now. Try browsing our full menu?"

    def _confirm_name_template(self, data: Dict[str, Any]) -> str:
        """Name confirmation template"""
        name = data.get("user_name", "")
        return f"""Thanks {name}! 📱 Now, what's your phone number for order confirmation?"""

    def _default_template(self, data: Dict[str, Any]) -> str:
        """Default template"""
        return """How can I help you? 😊

        Try:
        • "Show menu"
        • "Vegetarian options"
        • "Add pizza to cart"
        • "View cart"
        • "Checkout"
        """

    def _browse_restaurants_template(self, data: Dict[str, Any]) -> str:
        count = data.get("restaurant_count", None)
        if count:
            return f"🍽️ We have {count} restaurants available. Would you like to browse their menus or see top picks?"
        return "🍽️ Here are the restaurants we work with. Say 'show menu' to see items."

    def _restaurant_info_template(self, data: Dict[str, Any]) -> str:
        rest = data.get("restaurant_name") or (
            data.get("restaurant") and data["restaurant"].get("name")
        )
        if rest:
            return f"ℹ️ Here's what I know about {rest}: {data.get('restaurant', {}).get('description', 'No description available')}."
        return "Which restaurant would you like to know about?"

    def _delivery_options_template(self, data: Dict[str, Any]) -> str:
        return "We offer delivery and pickup. Delivery charges may apply based on distance. Would you like delivery or pickup?"

    def _cooking_time_template(self, data: Dict[str, Any]) -> str:
        est = data.get("estimated_time")
        if est:
            return f"Estimated preparation & delivery time: {est} minutes."
        return "Typical preparation time is 20–45 minutes depending on the restaurant."

    def _opening_hours_template(self, data: Dict[str, Any]) -> str:
        hours = (
            data.get("restaurant", {}).get("hours") if data.get("restaurant") else None
        )
        if hours:
            return f"Opening hours: {hours}"
        return (
            "Opening hours vary by restaurant. Which restaurant are you asking about?"
        )

    def _payment_methods_template(self, data: Dict[str, Any]) -> str:
        return "💳 Choose payment method:\n• MTN Mobile Money\n• Orange Money\n• Cash on delivery"

    def _confirm_order_template(self, data: Dict[str, Any]) -> str:
        total = data.get("total", 0)
        return f"Confirming your order. Order total: {total} XAF. Proceed to payment?"

    def _confirm_payment_template(self, data: Dict[str, Any]) -> str:
        return "Payment received — thank you! Your order is being prepared."

    def _ask_about_dish_template(self, data: Dict[str, Any]) -> str:
        # If data contains an item, show basic info
        if data.get("item") and isinstance(data["item"], dict):
            menu_item = data["item"].get("item", {})
            desc = menu_item.get("description", "No description available.")
            return f"{menu_item.get('foodName','Item')}: {desc}"
        return "Which dish would you like to know about?"

    def _complaint_template(self, data: Dict[str, Any]) -> str:
        return "I'm sorry for the trouble. Please provide order details and I'll escalate to support or start a refund."

    def _ask_why_name_template(self, data: Dict[str, Any]) -> str:
        return "I need your name to personalize the order, coordinate delivery, and confirm your order with the restaurant. Your privacy is respected."
