#!/usr/bin/env python3
"""
Export conversation logs to Rasa training format
"""
import sys
from datetime import datetime
from pathlib import Path

from config.logger import setup_logging
from utils.conversation_logger import conversation_logger

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


setup_logging()


def export_training_data():
    """Export high-confidence interactions to Rasa NLU format"""

    print("\n" + "=" * 80)
    print("EXPORT TRAINING DATA")
    print("=" * 80 + "\n")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"data/nlu_from_logs_{timestamp}.yml"

    print(f"📝 Exporting training data to: {output_file}")
    print("   Only including high-confidence interactions (≥80%)\n")

    if conversation_logger.export_for_rasa_training(
        output_file=output_file, min_confidence=0.8
    ):
        print("✅ Training data exported successfully!")
        print("\n📚 Next steps:")
        print("   1. Review the exported file: {output_file}")
        print("   2. Merge with existing training data if needed")
        print("   3. Retrain Rasa model: rasa train nlu")
        print("   4. Update config/config.py with new model path")
    else:
        print("❌ Failed to export training data")
        print("   Check that conversation logs exist")

    print("\n" + "=" * 80)


if __name__ == "__main__":
    try:
        export_training_data()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
