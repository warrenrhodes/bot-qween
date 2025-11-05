"""
State Machine for Checkout Flow
Handles state transitions, validation, and interruptions
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple

from config.config import Config
from config.logger import get_logger
from database.models import UserSession

logger = get_logger(__name__)


class CheckoutState(Enum):
    """Checkout flow states"""

    BROWSING = "BROWSING"
    AWAITING_PHONE = "AWAITING_PHONE"
    AWAITING_ADDRESS = "AWAITING_ADDRESS"
    AWAITING_PAYMENT_METHOD = "AWAITING_PAYMENT_METHOD"
    AWAITING_PAYMENT_NUMBER = "AWAITING_PAYMENT_NUMBER"
    CONFIRMING_ORDER = "CONFIRMING_ORDER"
    ORDER_COMPLETED = "ORDER_COMPLETED"
    ORDER_CANCELLED = "ORDER_CANCELLED"


class StateTransition:
    """Handles state transitions with validation"""

    @staticmethod
    def can_transition(from_state: str, to_state: str) -> bool:
        """Check if a state transition is valid"""

        # Define valid transitions
        valid_transitions = {
            "BROWSING": ["AWAITING_PHONE", "ORDER_CANCELLED"],
            "AWAITING_PHONE": ["AWAITING_ADDRESS", "BROWSING", "ORDER_CANCELLED"],
            "AWAITING_ADDRESS": [
                "AWAITING_PAYMENT_METHOD",
                "BROWSING",
                "ORDER_CANCELLED",
            ],
            "AWAITING_PAYMENT_METHOD": [
                "AWAITING_PAYMENT_NUMBER",
                "BROWSING",
                "ORDER_CANCELLED",
            ],
            "AWAITING_PAYMENT_NUMBER": [
                "CONFIRMING_ORDER",
                "BROWSING",
                "ORDER_CANCELLED",
            ],
            "CONFIRMING_ORDER": ["ORDER_COMPLETED", "BROWSING", "ORDER_CANCELLED"],
            "ORDER_COMPLETED": ["BROWSING"],
            "ORDER_CANCELLED": ["BROWSING"],
        }

        allowed = valid_transitions.get(from_state, [])
        return to_state in allowed

    @staticmethod
    def transition(session: UserSession, new_state: str) -> bool:
        """Transition to a new state"""
        old_state = session.state

        if StateTransition.can_transition(old_state, new_state):
            session.state = new_state
            logger.info(f"State transition: {old_state} -> {new_state}")
            return True
        else:
            logger.warning(f"Invalid state transition: {old_state} -> {new_state}")
            return False


@dataclass
class ValidationResult:
    """Result of input validation"""

    is_valid: bool
    error_message: Optional[str] = None
    normalized_value: Optional[str] = None


class InputValidator:
    """Validates user inputs for checkout flow"""

    @staticmethod
    def validate_phone(phone: str) -> ValidationResult:
        """Validate phone number"""
        import re

        # Clean input
        phone = phone.strip()

        # Patterns for Cameroon phone numbers
        patterns = [
            r"^(\+237|237)?[62]\d{8}$",  # Cameroon format
            r"^\d{9}$",  # 9 digits
        ]

        for pattern in patterns:
            if re.match(pattern, phone):
                # Normalize to +237 format
                cleaned = re.sub(r"[^\d]", "", phone)
                if len(cleaned) == 9:
                    normalized = f"+237{cleaned}"
                elif len(cleaned) == 12:
                    normalized = f"+{cleaned}"
                else:
                    normalized = phone

                return ValidationResult(is_valid=True, normalized_value=normalized)

        return ValidationResult(
            is_valid=False,
            error_message="Invalid phone number. Please use format: +237XXXXXXXXX or 6XXXXXXXX",
        )

    @staticmethod
    def validate_address(address: str) -> ValidationResult:
        """Validate delivery address"""
        address = address.strip()

        if len(address) < 5:
            return ValidationResult(
                is_valid=False,
                error_message="Address too short. Please provide a complete address.",
            )

        if len(address) > 200:
            return ValidationResult(
                is_valid=False,
                error_message="Address too long. Please provide a concise address.",
            )

        return ValidationResult(is_valid=True, normalized_value=address)

    @staticmethod
    def validate_payment_method(method: str) -> ValidationResult:
        """Validate payment method"""
        method_lower = method.lower().strip()

        valid_methods = {
            "mtn": "MTN Mobile Money",
            "mtn mobile money": "MTN Mobile Money",
            "mtn money": "MTN Mobile Money",
            "mobile money": "MTN Mobile Money",
            "orange": "Orange Money",
            "orange money": "Orange Money",
            "om": "Orange Money",
        }

        for key, normalized in valid_methods.items():
            if key in method_lower:
                return ValidationResult(is_valid=True, normalized_value=normalized)

        return ValidationResult(
            is_valid=False,
            error_message="Invalid payment method. Choose: MTN Mobile Money or Orange Money",
        )

    @staticmethod
    def validate_payment_number(number: str, payment_method: str) -> ValidationResult:
        """Validate payment phone number"""
        # Use same validation as phone number
        result = InputValidator.validate_phone(number)

        if result.is_valid:
            return ValidationResult(
                is_valid=True, normalized_value=result.normalized_value
            )
        else:
            return ValidationResult(
                is_valid=False,
                error_message=f"Invalid {payment_method} phone number. Use format: +237XXXXXXXXX",
            )


class CheckoutFlowManager:
    """
    Manages the checkout flow with interruption handling
    """

    def __init__(self):
        self.validator = InputValidator()
        logger.info("CheckoutFlowManager initialized")

    def start_checkout(self, session: UserSession) -> Tuple[bool, str]:
        """
        Start checkout process
        Returns: (success, message)
        """
        # Validate cart is not empty
        if not session.cart:
            return False, "🛒 Your cart is empty! Add items before checking out."

        # Transition to phone collection
        if StateTransition.transition(session, "AWAITING_PHONE"):
            return (
                True,
                "📱 Great! Let's complete your order. What's your phone number for delivery confirmation?",
            )

        return False, "Unable to start checkout. Please try again."

    def handle_phone_input(self, session: UserSession, phone: str) -> Tuple[bool, str]:
        """Handle phone number input"""

        # Check for cancellation
        if phone.lower() in ["cancel", "stop", "quit", "no"]:
            StateTransition.transition(session, "ORDER_CANCELLED")
            return (
                False,
                "❌ Checkout cancelled. Your cart is still saved. Type 'checkout' when ready!",
            )

        # Validate phone
        result = self.validator.validate_phone(phone)

        if result.is_valid:
            session.user_number = result.normalized_value

            # Transition to address
            if StateTransition.transition(session, "AWAITING_ADDRESS"):
                return (
                    True,
                    f"✅ Phone: {result.normalized_value}\n\n📍 Where should we deliver your order? (e.g., Akwa, Douala)",
                )
        else:
            return False, f"❌ {result.error_message}"

        return False, "Error processing phone number."

    def handle_address_input(
        self, session: UserSession, address: str
    ) -> Tuple[bool, str]:
        """Handle address input"""

        # Check for cancellation
        if address.lower() in ["cancel", "stop", "quit"]:
            StateTransition.transition(session, "ORDER_CANCELLED")
            return False, "❌ Checkout cancelled. Your cart is still saved."

        # Check for "back" command
        if address.lower() in ["back", "previous"]:
            StateTransition.transition(session, "AWAITING_PHONE")
            return False, "📱 Okay, let's re-enter your phone number:"

        # Validate address
        result = self.validator.validate_address(address)

        if result.is_valid:
            session.delivery_address = result.normalized_value

            # Transition to payment method
            if StateTransition.transition(session, "AWAITING_PAYMENT_METHOD"):
                return (
                    True,
                    f"""✅ Delivery to: {result.normalized_value}

💳 Choose your payment method:
• MTN Mobile Money
• Orange Money

Which would you like to use?""",
                )
        else:
            return False, f"❌ {result.error_message}"

        return False, "Error processing address."

    def handle_payment_method_input(
        self, session: UserSession, method: str
    ) -> Tuple[bool, str]:
        """Handle payment method selection"""

        # Check for cancellation
        if method.lower() in ["cancel", "stop", "quit"]:
            StateTransition.transition(session, "ORDER_CANCELLED")
            return False, "❌ Checkout cancelled."

        # Check for "back"
        if method.lower() in ["back", "previous"]:
            StateTransition.transition(session, "AWAITING_ADDRESS")
            return False, "📍 Okay, let's re-enter your delivery address:"

        # Validate payment method
        result = self.validator.validate_payment_method(method)

        if result.is_valid:
            session.payment_method = result.normalized_value

            # Transition to payment number
            if StateTransition.transition(session, "AWAITING_PAYMENT_NUMBER"):
                return (
                    True,
                    f"✅ Payment: {result.normalized_value}\n\n📱 Please provide your {result.normalized_value} phone number:",
                )
        else:
            return False, f"❌ {result.error_message}"

        return False, "Error processing payment method."

    def handle_payment_number_input(
        self, session: UserSession, number: str
    ) -> Tuple[bool, str]:
        """Handle payment number input"""

        # Check for cancellation
        if number.lower() in ["cancel", "stop", "quit"]:
            StateTransition.transition(session, "ORDER_CANCELLED")
            return False, "❌ Checkout cancelled."

        # Check for "back"
        if number.lower() in ["back", "previous"]:
            StateTransition.transition(session, "AWAITING_PAYMENT_METHOD")
            return False, "💳 Okay, choose your payment method again:"

        # Validate payment number
        result = self.validator.validate_payment_number(number, session.payment_method)

        if result.is_valid:
            session.payment_number = result.normalized_value

            # Transition to confirmation
            if StateTransition.transition(session, "CONFIRMING_ORDER"):
                return True, None  # Will show order summary in handler
        else:
            return False, f"❌ {result.error_message}"

        return False, "Error processing payment number."

    def handle_order_confirmation(
        self, session: UserSession, confirmation: str
    ) -> Tuple[bool, str, bool]:
        """
        Handle order confirmation
        Returns: (success, message, should_submit_order)
        """
        confirmation_lower = confirmation.lower().strip()

        # Check for confirmation
        if any(
            word in confirmation_lower
            for word in ["yes", "confirm", "ok", "correct", "proceed"]
        ):
            if StateTransition.transition(session, "ORDER_COMPLETED"):
                return True, "", True  # Signal to submit order

        # Check for cancellation
        elif any(
            word in confirmation_lower for word in ["no", "cancel", "stop", "wrong"]
        ):
            StateTransition.transition(session, "ORDER_CANCELLED")
            return (
                False,
                "❌ Order cancelled. Your cart is still saved. You can checkout again anytime!",
                False,
            )

        # Check for edit requests
        elif "edit" in confirmation_lower or "change" in confirmation_lower:
            StateTransition.transition(session, "AWAITING_PHONE")
            return False, "📝 Let's start over. What's your phone number?", False

        else:
            return (
                False,
                "Please confirm your order by typing 'yes' or 'confirm'. Type 'no' to cancel.",
                False,
            )

        return False, "Error processing confirmation.", False

    def handle_interruption(self, session: UserSession, intent: str) -> Optional[str]:
        """
        Handle interruption during checkout flow
        Returns message if interruption should be handled, None otherwise
        """
        # States where interruption is allowed
        interruptible_states = [
            "AWAITING_PHONE",
            "AWAITING_ADDRESS",
            "AWAITING_PAYMENT_METHOD",
            "AWAITING_PAYMENT_NUMBER",
        ]

        if session.state not in interruptible_states:
            return None

        # Intents that interrupt checkout
        interrupting_intents = [
            Config.ITENT_VARIATIONS.BROWSE_MENU.value,
            Config.ITENT_VARIATIONS.VIEW_CART.value,
            Config.ITENT_VARIATIONS.ADD_TO_CART.value,
        ]

        if intent in interrupting_intents:
            # Save checkout progress
            logger.info(f"Checkout interrupted by {intent}")
            return """⏸️ Checkout paused. I'll help you with that first.

When you're ready to continue checkout, just type 'checkout'."""

        return None


# Global checkout flow manager
checkout_manager = CheckoutFlowManager()
