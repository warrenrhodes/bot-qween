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


def interactive_conversation():
    """Interactive terminal-based chatbot for testing"""

    # Initialize components
    database = Database()
    cart_service = CartService(database)
    order_service = OrderService(cart_service)
    response_gen = ResponseGenerator()
    intent_handler = IntentHandler(database, cart_service, order_service, response_gen)
    nlp = NLPProcessor()

    # Create a user session
    session = UserSession(user_id="terminal_user")

    print("\n" + "=" * 60)
    print("🍽️  FOOD ORDERING CHATBOT - TERMINAL TEST")
    print("=" * 60)
    print("🤖 Bot: Hi there! 👋 Welcome to our food ordering chatbot! 🍔🍕🥗")
    print(
        "🤖 Bot: We have 3 restaurants available for you to choose from. Here are the cuisines they offer:"
    )
    print("🤖 Bot: 1. Cameroonian")
    print("🤖 Bot: 2. Italian")
    print("🤖 Bot: 3. British")
    print("🤖 Bot: 4. Continental")
    print("🤖 Bot: Feel free to ask me for more information or to place an order! 🍽️🛵")
    print("\n💡 Type 'quit' or 'exit' to end the conversation")
    print("-" * 60)

    while True:
        try:
            # Get user input
            user_input = input("\n👤 You: ").strip()

            if user_input.lower() in ["quit", "exit", "bye"]:
                print("🤖 Bot: Goodbye! Thanks for chatting with me! 👋🍽️")
                break

            if not user_input:
                continue

            # Process the message
            classification = nlp.process_message(user_input, session.context)

            print(
                f"🔍 Debug - Intent: {classification.intent} (confidence: {classification.confidence:.3f})"
            )
            print(
                f"🔍 Debug - Session state: {session.state}, Cart items: {len(session.cart) if session.cart else 0}"
            )

            # Debug: Show what cuisine search found
            if "cameroun" in user_input.lower() or "cameroonian" in user_input.lower():
                # Test the search directly
                cameroon_items = intent_handler._search_menu_items_by_food_type(
                    "Cameroon"
                )
                print(f"🔍 Debug - Found {len(cameroon_items)} Cameroon items:")
                for item_data in cameroon_items:
                    item = item_data["item"]
                    available = item.get("isAvailable", True)
                    print(f"   - {item['foodName']} (available: {available})")

            # Handle message through intent handler
            response = intent_handler.handle(
                classification.intent, classification.entities, session, user_input
            )

            print(f"🤖 Bot: {response}")

        except KeyboardInterrupt:
            print("\n\n🤖 Bot: Conversation interrupted. Goodbye! 👋")
            break
        except Exception as e:
            print(f"❌ Error: {e}")
            print("🤖 Bot: Sorry, I encountered an error. Please try again.")
            continue


if __name__ == "__main__":
    interactive_conversation()
