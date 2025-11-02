"""
Configuration module for the Spreeloop Telegram Bot.
Loads environment variables and provides configuration settings.
"""

import os
from typing import Optional

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Central configuration class for the bot."""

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
