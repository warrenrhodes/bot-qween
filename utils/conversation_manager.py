"""
Conversation Manager - Handles multi-turn dialogue and context
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from config.config import Config
from config.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ConversationTurn:
    """Single turn in a conversation"""

    timestamp: datetime
    user_message: str
    intent: str
    entities: Dict[str, Any]
    bot_response: str
    confidence: float
    session_state: str


@dataclass
class ConversationHistory:
    """Complete conversation history for a user"""

    user_id: str
    turns: List[ConversationTurn] = field(default_factory=list)
    start_time: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)

    # Context accumulation
    mentioned_restaurants: List[str] = field(default_factory=list)
    mentioned_foods: List[str] = field(default_factory=list)
    mentioned_cuisines: List[str] = field(default_factory=list)
    dietary_preferences: List[str] = field(default_factory=list)

    # User behavior
    total_queries: int = 0
    total_cart_adds: int = 0
    total_checkouts: int = 0

    def add_turn(
        self,
        user_message: str,
        intent: str,
        entities: Dict[str, Any],
        bot_response: str,
        confidence: float,
        session_state: str,
    ):
        """Add a new turn to conversation history"""
        turn = ConversationTurn(
            timestamp=datetime.now(),
            user_message=user_message,
            intent=intent,
            entities=entities,
            bot_response=bot_response,
            confidence=confidence,
            session_state=session_state,
        )

        self.turns.append(turn)
        self.last_activity = datetime.now()
        self.total_queries += 1

        # Update context tracking
        if intent == Config.ITENT_VARIATIONS.ADD_TO_CART.value:
            self.total_cart_adds += 1
        elif intent == "checkout":
            self.total_checkouts += 1

        # Track mentioned entities
        if "restaurant_name" in entities:
            rest = entities["restaurant_name"]
            if rest not in self.mentioned_restaurants:
                self.mentioned_restaurants.append(rest)

        if "food_name" in entities:
            food = entities["food_name"]
            if isinstance(food, list):
                self.mentioned_foods.extend(
                    [f for f in food if f not in self.mentioned_foods]
                )
            elif food not in self.mentioned_foods:
                self.mentioned_foods.append(food)

        if "cuisine_type" in entities:
            cuisine = entities["cuisine_type"]
            if cuisine not in self.mentioned_cuisines:
                self.mentioned_cuisines.append(cuisine)

        if "dietary_preference" in entities:
            pref = entities["dietary_preference"]
            if pref not in self.dietary_preferences:
                self.dietary_preferences.append(pref)

    def get_recent_turns(self, n: int = 5) -> List[ConversationTurn]:
        """Get last N turns"""
        return self.turns[-n:] if self.turns else []

    def get_last_intent(self) -> Optional[str]:
        """Get the intent from the last turn"""
        return self.turns[-1].intent if self.turns else None

    def get_context_summary(self) -> Dict[str, Any]:
        """Get summary of conversation context"""
        return {
            "last_intent": self.get_last_intent(),
            "recent_turns": len(self.get_recent_turns(3)),
            "mentioned_restaurants": self.mentioned_restaurants,
            "mentioned_foods": self.mentioned_foods[-5:],  # Last 5
            "mentioned_cuisines": self.mentioned_cuisines,
            "dietary_preferences": self.dietary_preferences,
            "total_queries": self.total_queries,
            "session_duration": (datetime.now() - self.start_time).seconds,
        }


class ConversationManager:
    """
    Manages conversation history and context for all users
    Provides context-aware features like:
    - Remembering previous queries
    - Disambiguation based on history
    - Personalization
    """

    def __init__(self):
        self.conversations: Dict[str, ConversationHistory] = {}
        self.session_timeout = timedelta(minutes=Config.SESSION_TIMEOUT_MINUTES)
        logger.info("ConversationManager initialized")

    def get_or_create_conversation(self, user_id: str) -> ConversationHistory:
        """Get existing conversation or create new one"""

        # Check if conversation exists and is still active
        if user_id in self.conversations:
            conv = self.conversations[user_id]

            # Check timeout
            if datetime.now() - conv.last_activity > self.session_timeout:
                logger.info(f"Conversation timed out for user {user_id}, creating new")
                self.conversations[user_id] = ConversationHistory(user_id=user_id)

            return self.conversations[user_id]

        # Create new conversation
        logger.info(f"Creating new conversation for user {user_id}")
        self.conversations[user_id] = ConversationHistory(user_id=user_id)
        return self.conversations[user_id]

    def add_turn(
        self,
        user_id: str,
        user_message: str,
        intent: str,
        entities: Dict[str, Any],
        bot_response: str,
        confidence: float,
        session_state: str,
    ):
        """Add a turn to the user's conversation"""
        conv = self.get_or_create_conversation(user_id)
        conv.add_turn(
            user_message, intent, entities, bot_response, confidence, session_state
        )
        logger.debug(f"Added turn for user {user_id}, total turns: {len(conv.turns)}")

    def get_context(self, user_id: str) -> Dict[str, Any]:
        """Get conversation context for a user"""
        conv = self.get_or_create_conversation(user_id)
        return conv.get_context_summary()

    def should_clarify_restaurant(self, user_id: str, intent: str) -> bool:
        """
        Determine if we should ask which restaurant
        Based on conversation history
        """
        conv = self.get_or_create_conversation(user_id)

        # If user has only mentioned one restaurant, assume that one
        if len(conv.mentioned_restaurants) == 1:
            return False

        # If browsing/searching without restaurant context, ask
        if (
            intent in [Config.ITENT_VARIATIONS.BROWSE_MENU.value]
            and not conv.mentioned_restaurants
        ):
            return True

        return False

    def get_implicit_restaurant(self, user_id: str) -> Optional[str]:
        """
        Get restaurant from context if user didn't specify
        """
        conv = self.get_or_create_conversation(user_id)

        # Return last mentioned restaurant
        if conv.mentioned_restaurants:
            return conv.mentioned_restaurants[-1]

        return None

    def detect_intent_change(self, user_id: str, new_intent: str) -> bool:
        """
        Detect if user is changing topics/intents
        Useful for handling interruptions in checkout flow
        """
        conv = self.get_or_create_conversation(user_id)
        last_intent = conv.get_last_intent()

        if not last_intent:
            return False

        # Detect major intent changes
        checkout_intents = ["checkout"]
        browse_intents = [
            Config.ITENT_VARIATIONS.BROWSE_MENU.value,
            Config.ITENT_VARIATIONS.BROWSE_RESTAURANT.value,
        ]

        # User was checking out but now wants to browse
        if last_intent in checkout_intents and new_intent in browse_intents:
            logger.info(f"Intent change detected: {last_intent} -> {new_intent}")
            return True

        return False

    def get_disambiguation_context(
        self, user_id: str, entities: Dict
    ) -> Dict[str, Any]:
        """
        Provide context for disambiguating ambiguous queries
        """
        conv = self.get_or_create_conversation(user_id)

        context = {
            "last_restaurant": (
                conv.mentioned_restaurants[-1] if conv.mentioned_restaurants else None
            ),
            "recent_foods": conv.mentioned_foods[-3:],
            "dietary_prefs": conv.dietary_preferences,
            "last_intent": conv.get_last_intent(),
        }

        return context

    def suggest_based_on_history(self, user_id: str) -> Dict[str, Any]:
        """
        Generate suggestions based on conversation history
        """
        conv = self.get_or_create_conversation(user_id)

        suggestions = {
            "restaurants": conv.mentioned_restaurants[-2:],  # Last 2 restaurants
            "cuisines": conv.mentioned_cuisines,
            "dietary": conv.dietary_preferences,
        }

        return suggestions

    def clear_conversation(self, user_id: str):
        """Clear conversation history for a user"""
        if user_id in self.conversations:
            del self.conversations[user_id]
            logger.info(f"Cleared conversation for user {user_id}")

    def get_stats(self) -> Dict[str, Any]:
        """Get overall conversation statistics"""
        return {
            "active_conversations": len(self.conversations),
            "total_turns": sum(len(conv.turns) for conv in self.conversations.values()),
            "avg_turns_per_user": (
                sum(len(conv.turns) for conv in self.conversations.values())
                / len(self.conversations)
                if self.conversations
                else 0
            ),
        }


# Global conversation manager
conversation_manager = ConversationManager()
