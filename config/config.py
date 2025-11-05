"""
Configuration module for the Spreeloop Telegram Bot.
Loads environment variables and provides configuration settings.
"""

import os
from enum import Enum
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class _ITENT_VARIATIONS(Enum):
    FAILED_ACTION = "failed_action"
    ADD_TO_CART = "add_to_cart"
    GREET = "greet"
    AFFIRM = "affirm"
    GOODBYE = "goodbye"
    THANK = "thank"
    DENY = "deny"
    BROWSE_RESTAURANT = "browse_restaurants"
    BROWSE_MENU = "browse_menu"
    BROWSE_BY_CUISINE = "browse_by_cuisine"
    SEARCH_BY_FOOD_NAME = "search_by_food_name"
    SEARCH_WITH_DIETARY_PREFERENCE = "search_with_dietary_preference"
    SEARCH_BY_PRICE = "search_by_price"
    SEARCH_COMBINED_FILTERS = "search_combined_filters"
    ASK_RESTAURANT_INFO = "ask_restaurant_info"
    ASK_ITEM_SELECTION = "ask_item_selection"
    CHECKOUT = "checkout"
    ASK_ADDRESS = "ask_address"
    CONFIR_ORDER = "confirm_order"
    EMPTY_CART_CHECKOUT = "empty_cart_checkout"
    PHONE_REFUSAL = "phone_refusal"
    PHONE_EXPLANATION = "phone_explanation"
    ASK_PHONE = "ask_phone"
    ASK_WHY_NAME = "ask_why_name"
    PROVIDE_NAME = "provide_name"
    ASK_PAYMENT_METHODS = "ask_payment_methods"
    PROVIDE_DELIVERY_ADDRESS = "provide_delivery_address"
    VIEW_CART = "view_cart"


class Config:
    """Central configuration class for the bot."""

    BASE_DIR = Path(__file__).parent.parent
    MODELS_DIR = BASE_DIR / "models"
    DATA_DIR = BASE_DIR / "data"
    CONVERSATIONS_DIR = BASE_DIR / "conversations"

    # Rasa Configuration
    RASA_MODEL_PATH: str = os.getenv(
        "RASA_MODEL_PATH", str(MODELS_DIR / "20251104-220827-simple-cabin.tar.gz")
    )  # Update with your model name
    RASA_CONFIDENCE_THRESHOLD: float = (
        0.6  # Minimum confidence for intent classification
    )
    LLM_MODEL = "google/gemini-2.0-flash-exp:free"
    LLM_TEMPERATURE = 0.7

    USE_LLM_FALLBACK: bool = os.getenv("USE_LLM_FALLBACK", "true").lower() == "true"

    # Session Management
    SESSION_TIMEOUT_MINUTES = 30
    MAX_CART_ITEMS = 50

    # Conversation Logging
    ENABLE_CONVERSATION_LOGGING = True
    CONVERSATION_LOG_PATH = str(CONVERSATIONS_DIR / "conversations.jsonl")

    # Intent Handling
    INTENT_CONFIDENCE_THRESHOLD = 0.5
    MAX_SEARCH_RESULTS = 10

    # Database Validation
    STRICT_DATABASE_MODE = True  # Only respond with actual database items
    FUZZY_MATCH_THRESHOLD = 0.6  # For food name matching

    # Response Generation
    MAX_RESPONSE_LENGTH = 500
    INCLUDE_EMOJIS = True

    # Telegram Configuration
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")

    # Firebase Configuration
    FIREBASE_CREDENTIALS_PATH: str = os.getenv(
        "FIREBASE_CREDENTIALS_PATH", "./firebase-credentials.json"
    )

    # OpenRouter/LLM Configuration
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    USE_RASA: str = os.getenv("USE_RASA", "true")
    RASA_SERVER_URL: str = os.getenv("RASA_SERVER_URL", "http://localhost:5005")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    GPT_MODEL: str = os.getenv("GPT_MODEL", "openai/gpt-4o-mini")
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"

    PAYMENT_METHODS = ["MTN Mobile Money", "Orange Money"]

    # Backend API Configuration
    ORDER_API_URL: str = os.getenv(
        "ORDER_API_URL",
        "https://europe-west1-place-test-77357.cloudfunctions.net/createNewOrderV2",
    )
    PAYMENT_API_URL: str = os.getenv(
        "PAYMENT_API_URL",
        "https://europe-west1-place-test-77357.cloudfunctions.net/createPayment",
    )

    # Bot Behavior Configuration
    DEFAULT_LANGUAGE: str = os.getenv("DEFAULT_LANGUAGE", "en")
    ENABLE_LLM: bool = os.getenv("ENABLE_LLM", "true").lower() == "true"
    ENABLE_LOGGING: bool = os.getenv("ENABLE_LOGGING", "true").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Currency Configuration
    CURRENCY: str = os.getenv("CURRENCY", "XAF")
    CURRENCY_SYMBOL: str = os.getenv("CURRENCY_SYMBOL", "FCFA")

    # Bot Settings
    MAX_RETRIES: int = 3
    REQUEST_TIMEOUT: int = 30

    # Firebase Collections
    RESTAURANTS_COLLECTION: str = "restaurants"
    MENU_ITEMS_COLLECTION: str = "menuItems"
    ORDERS_COLLECTION: str = "orders"
    USERS_COLLECTION: str = "users"

    # Text Matching Settings
    FUZZY_MATCH_THRESHOLD = 0.75  # Lower threshold for better matches
    FUZZY_MATCH_ENABLED = True

    ITENT_VARIATIONS = _ITENT_VARIATIONS

    @classmethod
    def validate(cls) -> bool:
        """
        Validate that all required configuration is present.

        Returns:
            bool: True if configuration is valid, False otherwise
        """
        required_fields = [
            ("TELEGRAM_BOT_TOKEN", cls.TELEGRAM_BOT_TOKEN),
            ("FIREBASE_CREDENTIALS_PATH", cls.FIREBASE_CREDENTIALS_PATH),
        ]

        if missing_fields := [
            field_name for field_name, field_value in required_fields if not field_value
        ]:
            print(f"❌ Missing required configuration: {', '.join(missing_fields)}")
            return False

        # Check if Firebase credentials file exists
        if not os.path.exists(cls.FIREBASE_CREDENTIALS_PATH):
            print(
                f"❌ Firebase credentials file not found: {cls.FIREBASE_CREDENTIALS_PATH}"
            )
            return False

        return True

    @classmethod
    def print_config(cls) -> None:
        """Print current configuration (without sensitive data)."""
        print("\n" + "=" * 50)
        print("🤖 SPREELOOP BOT CONFIGURATION")
        print("=" * 50)
        print(
            f"Telegram Bot: {'✓ Configured' if cls.TELEGRAM_BOT_TOKEN else '✗ Missing'}"
        )
        print(
            f"Firebase: {'✓ Configured' if os.path.exists(cls.FIREBASE_CREDENTIALS_PATH) else '✗ Missing'}"
        )
        print(
            f"OpenRouter: {'✓ Configured' if cls.OPENROUTER_API_KEY else '✗ Missing (Rule-based only)'}"
        )
        print(f"LLM Enabled: {cls.ENABLE_LLM}")
        print(f"Default Language: {cls.DEFAULT_LANGUAGE}")
        print(f"Currency: {cls.CURRENCY_SYMBOL}")
        print(f"Log Level: {cls.LOG_LEVEL}")
        print("=" * 50 + "\n")


# Create a global config instance
config = Config()
