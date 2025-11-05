#!/usr/bin/env python3
"""
Analyze conversation logs for insights and training data generation
"""
import sys
from pathlib import Path

from config.logger import setup_logging
from utils.conversation_logger import conversation_logger

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


setup_logging()


def analyze_conversations():
    """Analyze all logged conversations"""

    print("\n" + "=" * 80)
    print("CONVERSATION ANALYTICS")
    print("=" * 80 + "\n")

    # Get overall stats
    stats = conversation_logger.get_conversation_stats()

    print("📊 Overall Statistics:")
    print(f"  Total Interactions: {stats.get('total_interactions', 0)}")
    print(f"  Unique Users: {stats.get('unique_users', 0)}")
    print(f"  Average Confidence: {stats.get('avg_confidence', 0):.2%}")
    print(f"  Low Confidence Count: {stats.get('low_confidence_count', 0)}")
    print(f"  Errors: {stats.get('errors', 0)}")

    print("\n📈 Intent Distribution:")
    intents = stats.get("intents", {})
    for intent, count in sorted(intents.items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"  {intent}: {count}")

    # Get low-confidence interactions
    print("\n⚠️  Low Confidence Interactions (< 70%):")
    if low_conf := conversation_logger.get_misclassified_intents(threshold=0.7):
        print(f"  Found {len(low_conf)} interactions needing review\n")

        # Group by intent
        by_intent = {}
        for interaction in low_conf[:20]:  # Show first 20
            intent = interaction["intent"]["name"]
            if intent not in by_intent:
                by_intent[intent] = []
            by_intent[intent].append(interaction)

        for intent, interactions in by_intent.items():
            print(f"  Intent: {intent} ({len(interactions)} examples)")
            for interaction in interactions[:3]:  # Show 3 examples per intent
                msg = interaction["message"]
                conf = interaction["intent"]["confidence"]
                print(f'    - "{msg}" (confidence: {conf:.2f})')
    else:
        print("  None found - all interactions have good confidence!")

    # Recommendations
    print("\n💡 Recommendations:")
    if stats.get("low_confidence_count", 0) > 10:
        print("  ⚠️  Consider retraining Rasa with additional examples")
        print("     Run: python scripts/export_training_data.py")
    else:
        print("  ✅ Intent classification is performing well!")

    if stats.get("errors", 0) > 5:
        print(f"  ⚠️  {stats['errors']} errors detected - review logs")
    else:
        print("  ✅ Low error rate")

    print("\n" + "=" * 80)


if __name__ == "__main__":
    try:
        analyze_conversations()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
