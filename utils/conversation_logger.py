"""
Conversation Logger - Persists all conversations to JSON for training
"""

import json
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Optional

from config.config import Config
from config.logger import get_logger

logger = get_logger(__name__)


class ConversationLogger:
    """
    Logs all conversations to JSONL format for:
    1. Rasa retraining
    2. Analytics
    3. Debugging
    4. User behavior analysis
    """

    def __init__(self):
        self.log_file = Path(Config.CONVERSATION_LOG_PATH)
        self.enabled = Config.ENABLE_CONVERSATION_LOGGING
        self.lock = Lock()  # Thread-safe writing

        # Ensure directory exists
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

        logger.info(f"ConversationLogger initialized - Enabled: {self.enabled}")

    def log_interaction(
        self,
        user_id: str,
        message: str,
        intent: str,
        entities: Dict[str, Any],
        confidence: float,
        response: str,
        session_state: str,
        cart_items: int = 0,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """Log a single user-bot interaction"""

        if not self.enabled:
            return

        interaction = {
            "timestamp": datetime.now().isoformat(),
            "user_id": user_id,
            "message": message,
            "intent": {"name": intent, "confidence": confidence},
            "entities": entities,
            "response": response,
            "session_state": session_state,
            "cart_items": cart_items,
            "metadata": metadata or {},
        }

        # Write to JSONL file (one JSON per line)
        with self.lock:
            try:
                with open(self.log_file, "a", encoding="utf-8") as f:
                    f.write(json.dumps(interaction, ensure_ascii=False) + "\n")
                logger.debug(f"Logged interaction for user {user_id}")
            except Exception as e:
                logger.error(f"Failed to log interaction: {e}")

    def log_error(
        self,
        user_id: str,
        message: str,
        error: str,
        context: Optional[Dict[str, Any]] = None,
    ):
        """Log an error that occurred during processing"""

        if not self.enabled:
            return

        error_log = {
            "timestamp": datetime.now().isoformat(),
            "type": "error",
            "user_id": user_id,
            "message": message,
            "error": error,
            "context": context or {},
        }

        with self.lock:
            try:
                with open(self.log_file, "a", encoding="utf-8") as f:
                    f.write(json.dumps(error_log, ensure_ascii=False) + "\n")
                logger.debug(f"Logged error for user {user_id}")
            except Exception as e:
                logger.error(f"Failed to log error: {e}")

    def get_user_conversations(
        self, user_id: str, limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Get conversation history for a specific user"""

        if not self.log_file.exists():
            return []

        conversations = []

        try:
            with open(self.log_file, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue

                    interaction = json.loads(line)
                    if interaction.get("user_id") == user_id:
                        conversations.append(interaction)

                    if limit and len(conversations) >= limit:
                        break

            logger.debug(
                f"Retrieved {len(conversations)} interactions for user {user_id}"
            )
            return conversations

        except Exception as e:
            logger.error(f"Failed to retrieve conversations: {e}")
            return []

    def get_misclassified_intents(self, threshold: float = 0.7) -> List[Dict[str, Any]]:
        """
        Get interactions where intent confidence was below threshold
        These are candidates for additional training
        """

        if not self.log_file.exists():
            return []

        low_confidence = []

        try:
            with open(self.log_file, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue

                    interaction = json.loads(line)
                    if interaction.get("type") == "error":
                        continue

                    intent_data = interaction.get("intent", {})
                    confidence = intent_data.get("confidence", 1.0)

                    if confidence < threshold:
                        low_confidence.append(interaction)

            logger.info(f"Found {len(low_confidence)} low-confidence interactions")
            return low_confidence

        except Exception as e:
            logger.error(f"Failed to get misclassified intents: {e}")
            return []

    def export_for_rasa_training(
        self, output_file: str, min_confidence: float = 0.8
    ) -> bool:
        """
        Export high-confidence interactions to Rasa NLU training format
        """

        if not self.log_file.exists():
            logger.warning("No conversation log found")
            return False

        # Collect training examples by intent
        training_data = {}

        try:
            with open(self.log_file, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue

                    interaction = json.loads(line)
                    if interaction.get("type") == "error":
                        continue

                    intent_data = interaction.get("intent", {})
                    intent_name = intent_data.get("name")
                    confidence = intent_data.get("confidence", 0.0)

                    # Only use high-confidence examples for training
                    if confidence >= min_confidence:
                        message = interaction.get("message")

                        if intent_name not in training_data:
                            training_data[intent_name] = []

                        training_data[intent_name].append(message)

            # Write to Rasa NLU format
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, "w", encoding="utf-8") as f:
                f.write("# Generated from conversation logs\n")
                f.write("# High-confidence examples only\n\n")
                f.write('version: "3.1"\n\n')
                f.write("nlu:\n")

                for intent, examples in training_data.items():
                    f.write(f"- intent: {intent}\n")
                    f.write("  examples: |\n")
                    for example in examples[:50]:  # Limit to 50 per intent
                        f.write(f"    - {example}\n")
                    f.write("\n")

            logger.info(f"Exported {len(training_data)} intents to {output_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to export for Rasa training: {e}")
            return False

    def get_conversation_stats(self) -> Dict[str, Any]:
        """Get statistics about logged conversations"""

        if not self.log_file.exists():
            return {"total_interactions": 0}

        stats = {
            "total_interactions": 0,
            "unique_users": set(),
            "intents": {},
            "errors": 0,
            "avg_confidence": 0.0,
            "low_confidence_count": 0,
        }

        confidences = []

        try:
            with open(self.log_file, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue

                    interaction = json.loads(line)

                    if interaction.get("type") == "error":
                        stats["errors"] += 1
                        continue

                    stats["total_interactions"] += 1
                    stats["unique_users"].add(interaction.get("user_id"))

                    intent_data = interaction.get("intent", {})
                    intent_name = intent_data.get("name")
                    confidence = intent_data.get("confidence", 0.0)

                    confidences.append(confidence)

                    if confidence < 0.7:
                        stats["low_confidence_count"] += 1

                    if intent_name:
                        stats["intents"][intent_name] = (
                            stats["intents"].get(intent_name, 0) + 1
                        )

            stats["unique_users"] = len(stats["unique_users"])
            stats["avg_confidence"] = (
                sum(confidences) / len(confidences) if confidences else 0.0
            )

            return stats

        except Exception as e:
            logger.error(f"Failed to get conversation stats: {e}")
            return stats


# Global logger instance
conversation_logger = ConversationLogger()
