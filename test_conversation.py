#!/usr/bin/env python3
"""
Simple test script to simulate the improved conversation flow
"""

from actions.cart_service import CartService
from actions.intent_handler import IntentHandler
from actions.nlp_processor import NLPProcessor
from actions.order_service import OrderService
from actions.response_generator import ResponseGenerator
from database.database import Database
from database.models import UserSession


def simulate_conversation():
    """Simulate the conversation flow with the improvements"""

    # Initialize components
    database = Database()
    cart_service = CartService(database)
    order_service = OrderService(cart_service)
    response_gen = ResponseGenerator()
    intent_handler = IntentHandler(database, cart_service, order_service, response_gen)
    nlp = NLPProcessor()

    # Create a user session
    session = UserSession(user_id="test_user")

    print("🤖 Bot: Hi there! 👋 Welcome to our food ordering chatbot! 🍔🍕🥗")
    print(
        "We have 3 restaurants available for you to choose from. Here are the cuisines they offer:"
    )
    print("1. Cameroonian")
    print("2. Italian")
    print("3. British")
    print("4. Continental")
    print("Feel free to ask me for more information or to place an order! 🍽️🛵")

    # Simulate user messages
    user_messages = [
        "I want a pizza",
        "No",  # User indicates they're done adding items
    ]

    for message in user_messages:
        print(f"\n👤 User: {message}")

        # Process the message
        classification = nlp.process_message(message, session.context)
        print(
            f"🤖 Intent classified as: {classification.intent} (confidence: {classification.confidence})"
        )
        print(
            f"🤖 Session state: {session.state}, Cart items: {len(session.cart) if session.cart else 0}"
        )
        response = intent_handler.handle(
            classification.intent, classification.entities, session, message
        )

        print(f"🤖 Bot: {response}")

        # If this is the "No" message, simulate the checkout flow
        if message.lower() == "no":
            print("\n--- TESTING: Checkout flow after 'No' response ---")

            # Test phone number question handling
            phone_message = "Why do you need my phone number?"
            print(f"👤 User: {phone_message}")
            response = intent_handler.handle("checkout", {}, session, phone_message)
            print(f"🤖 Bot: {response}")

            # Test refusal to provide phone number
            refusal_message = "+237696689073"
            print(f"👤 User: {refusal_message}")
            response = intent_handler.handle("checkout", {}, session, refusal_message)
            print(f"🤖 Bot: {response}")
            print(f"🤖 Session state after refusal: {session.state}")

            # Test that checkout is blocked now
            checkout_message = "checkout"
            print(f"\n👤 User: {checkout_message}")
            response = intent_handler.handle("checkout", {}, session, checkout_message)
            print(f"🤖 Bot: {response}")

            break


if __name__ == "__main__":
    simulate_conversation()
