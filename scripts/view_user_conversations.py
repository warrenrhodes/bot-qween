#!/usr/bin/env python3
"""
View conversation history for a specific user
"""
import sys
from pathlib import Path

from config.logger import setup_logging
from utils.conversation_logger import conversation_logger

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

setup_logging()


def view_user_conversations(user_id: str, limit: int = 20):
    """View conversations for a specific user"""

    print("\n" + "=" * 80)
    print(f"CONVERSATION HISTORY FOR USER: {user_id}")
    print("=" * 80 + "\n")

    conversations = conversation_logger.get_user_conversations(user_id, limit=limit)

    if not conversations:
        print(f"❌ No conversations found for user {user_id}")
        print("\nPossible reasons:")
        print("  - User ID doesn't exist")
        print("  - No conversation logs yet")
        return

    print(f"📝 Showing last {len(conversations)} interactions:\n")

    for i, interaction in enumerate(conversations, 1):
        if interaction.get("type") == "error":
            print(f"{i}. ❌ ERROR")
            print(f"   Timestamp: {interaction.get('timestamp')}")
            print(f"   Message: {interaction.get('message')}")
            print(f"   Error: {interaction.get('error')}")
            print()
            continue

        timestamp = interaction.get("timestamp", "")
        message = interaction.get("message", "")
        intent_data = interaction.get("intent", {})
        intent = intent_data.get("name", "unknown")
        confidence = intent_data.get("confidence", 0)
        entities = interaction.get("entities", {})
        response = interaction.get("response", "")[:100]  # First 100 chars
        state = interaction.get("session_state", "")

        print(f"{i}. 💬 {timestamp}")
        print(f"   User: {message}")
        print(f"   Intent: {intent} ({confidence:.2f})")
        if entities:
            print(f"   Entities: {entities}")
        print(f"   State: {state}")
        print(f"   Bot: {response}...")
        print()

    print("=" * 80)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/view_user_conversations.py <user_id> [limit]")
        print("\nExample: python scripts/view_user_conversations.py 123456789 10")
        sys.exit(1)

    _user_id = sys.argv[1]
    _limit = int(sys.argv[2]) if len(sys.argv) > 2 else 20

    try:
        view_user_conversations(_user_id, _limit)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
