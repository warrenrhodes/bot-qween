"""
Advanced Disambiguation Logic
Handles ambiguous queries with clarification questions
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from config.config import Config
from config.logger import get_logger
from database.database import Database

logger = get_logger(__name__)


@dataclass
class DisambiguationOption:
    """Single disambiguation option"""

    id: str
    display_text: str
    data: Dict[str, Any]


@dataclass
class DisambiguationRequest:
    """Disambiguation request to present to user"""

    question: str
    options: List[DisambiguationOption]
    context_type: str  # "restaurant", "food_item", "cuisine", etc.


class DisambiguationHandler:
    """
    Handles ambiguous queries by asking clarifying questions
    """

    def __init__(self, database: Database):
        self.db = database
        logger.info("DisambiguationHandler initialized")

    def detect_ambiguity(
        self,
        intent: str,
        entities: Dict[str, Any],
        results: List[Dict[str, Any]],
        confidence: float,
    ) -> Optional[DisambiguationRequest]:
        """
        Detect if query is ambiguous and needs clarification
        Returns DisambiguationRequest if clarification needed
        """

        # Case 1: Multiple food items with same/similar name
        if (
            intent
            in [
                Config.ITENT_VARIATIONS.ADD_TO_CART.value,
                Config.ITENT_VARIATIONS.BROWSE_MENU.value,
            ]
            and len(results) > 1
        ):
            food_name = entities.get("food_name")
            if food_name:
                return self._disambiguate_food_items(results, food_name)

        # Case 2: No restaurant specified but multiple restaurants have the item
        if intent == Config.ITENT_VARIATIONS.BROWSE_MENU.value and not entities.get(
            "restaurant_name"
        ):
            restaurants = set(item["restaurant_name"] for item in results)
            if len(restaurants) > 1:
                return self._disambiguate_restaurants(list(restaurants))

        # Case 3: Low confidence intent classification
        if confidence < 0.6:
            return self._disambiguate_intent(intent, entities)

        # Case 4: Cuisine search with no results
        if intent == "browse_by_cuisine" and len(results) == 0:
            cuisine = entities.get("cuisine_type")
            if cuisine:
                return self._suggest_alternative_cuisines(cuisine)

        return None

    def _disambiguate_food_items(
        self, items: List[Dict[str, Any]], food_name: str
    ) -> DisambiguationRequest:
        """Create disambiguation for multiple food items"""
        options = []

        for i, item in enumerate(items[:5], 1):  # Max 5 options
            item_data = item["item"]
            restaurant = item["restaurant_name"]
            price = item_data["priceInXAF"]

            display = f"{i}. {item_data['foodName']} - {price} XAF ({restaurant})"

            options.append(
                DisambiguationOption(
                    id=f"{item['restaurant_id']}:{item['item_id']}",
                    display_text=display,
                    data=item,
                )
            )

        question = f"I found multiple '{food_name}' options. Which one would you like?"

        return DisambiguationRequest(
            question=question, options=options, context_type="food_item"
        )

    def _disambiguate_restaurants(
        self, restaurants: List[str]
    ) -> DisambiguationRequest:
        """Create disambiguation for multiple restaurants"""
        options = []

        for i, restaurant in enumerate(restaurants[:5], 1):
            options.append(
                DisambiguationOption(
                    id=restaurant,
                    display_text=f"{i}. {restaurant}",
                    data={"restaurant_name": restaurant},
                )
            )

        question = "Which restaurant would you like to order from?"

        return DisambiguationRequest(
            question=question, options=options, context_type="restaurant"
        )

    def _disambiguate_intent(
        self, intent: str, entities: Dict[str, Any]
    ) -> Optional[DisambiguationRequest]:
        """Create disambiguation for unclear intent"""

        # Common ambiguous scenarios
        possible_intents = {
            "general_question": [
                ("Browse menu", Config.ITENT_VARIATIONS.BROWSE_MENU.value),
                ("Search for specific item", Config.ITENT_VARIATIONS.BROWSE_MENU.value),
                (
                    "View cart",
                    Config.ITENT_VARIATIONS.VIEW_CART.value,
                ),
                ("Get help", "help"),
            ]
        }

        if intent in possible_intents:
            options = []
            for i, (display, intent_name) in enumerate(possible_intents[intent], 1):
                options.append(
                    DisambiguationOption(
                        id=intent_name,
                        display_text=f"{i}. {display}",
                        data={"intent": intent_name},
                    )
                )

            question = "I'm not sure what you'd like to do. Please choose:"

            return DisambiguationRequest(
                question=question, options=options, context_type="intent"
            )

        return None

    def _suggest_alternative_cuisines(
        self, requested_cuisine: str
    ) -> DisambiguationRequest:
        """Suggest alternative cuisines when requested one not available"""

        # Get all available cuisines
        available = self.db.get_all_cuisines()

        options = []
        for i, cuisine in enumerate(available[:5], 1):
            options.append(
                DisambiguationOption(
                    id=cuisine,
                    display_text=f"{i}. {cuisine}",
                    data={"cuisine_type": cuisine},
                )
            )

        question = (
            f"Sorry, we don't have '{requested_cuisine}' cuisine. Try these instead:"
        )

        return DisambiguationRequest(
            question=question, options=options, context_type="cuisine"
        )

    def format_disambiguation_message(self, request: DisambiguationRequest) -> str:
        """Format disambiguation request as user message"""
        message = f"{request.question}\n\n"

        for option in request.options:
            message += f"{option.display_text}\n"

        message += "\nReply with the number of your choice (e.g., '1' or '2')"

        return message

    def parse_disambiguation_response(
        self, response: str, request: DisambiguationRequest
    ) -> Optional[DisambiguationOption]:
        """
        Parse user's response to disambiguation
        Returns selected option or None if invalid
        """
        response = response.strip().lower()

        # Try to parse as number
        try:
            choice_num = int(response)
            if 1 <= choice_num <= len(request.options):
                return request.options[choice_num - 1]
        except ValueError:
            pass

        # Try to match by text
        for option in request.options:
            if response in option.display_text.lower():
                return option

        return None


class DisambiguationManager:
    """
    Manages disambiguation state for users
    Tracks active disambiguation requests
    """

    def __init__(self):
        self.active_requests: Dict[str, DisambiguationRequest] = {}
        logger.info("DisambiguationManager initialized")

    def has_active_disambiguation(self, user_id: str) -> bool:
        """Check if user has an active disambiguation request"""
        return user_id in self.active_requests

    def set_disambiguation(self, user_id: str, request: DisambiguationRequest):
        """Set active disambiguation request for user"""
        self.active_requests[user_id] = request
        logger.info(f"Set disambiguation for user {user_id}: {request.context_type}")

    def get_disambiguation(self, user_id: str) -> Optional[DisambiguationRequest]:
        """Get active disambiguation request"""
        return self.active_requests.get(user_id)

    def clear_disambiguation(self, user_id: str):
        """Clear disambiguation request"""
        if user_id in self.active_requests:
            del self.active_requests[user_id]
            logger.debug(f"Cleared disambiguation for user {user_id}")

    def handle_disambiguation_response(
        self, user_id: str, response: str, handler: DisambiguationHandler
    ) -> Tuple[bool, Optional[DisambiguationOption]]:
        """
        Handle user's response to disambiguation
        Returns: (success, selected_option)
        """
        request = self.get_disambiguation(user_id)
        if not request:
            return False, None

        selected = handler.parse_disambiguation_response(response, request)

        if selected:
            self.clear_disambiguation(user_id)
            return True, selected
        else:
            return False, None


# Global instances
disambiguation_handler = None  # Will be initialized with database
disambiguation_manager = DisambiguationManager()


def initialize_disambiguation(database: Database):
    """Initialize disambiguation handler with database"""
    global disambiguation_handler
    disambiguation_handler = DisambiguationHandler(database)
    logger.info("Disambiguation system initialized")
