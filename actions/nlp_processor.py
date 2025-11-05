"""
NLP Processor with embedded Rasa NLU
Handles intent classification and entity extraction
"""

import json
from pathlib import Path
from typing import Any, Dict, Tuple

from langchain.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from rasa.core.agent import Agent

from config.config import Config
from config.logger import get_logger

logger = get_logger(__name__)


class IntentClassification:
    """Intent classification result"""

    def __init__(self, intent: str, entities: Dict[str, Any], confidence: float):
        self.intent = intent
        self.entities = entities
        self.confidence = confidence

    def __repr__(self):
        return f"IntentClassification(intent='{self.intent}', confidence={self.confidence:.2f}, entities={self.entities})"


class NLPProcessor:
    """NLP processor with embedded Rasa NLU"""

    def __init__(self):
        self.rasa_agent = None
        self.use_rasa = Config.USE_RASA
        self.use_llm_fallback = Config.USE_LLM_FALLBACK

        # Initialize Rasa
        if self.use_rasa:
            self._initialize_rasa()

        # Initialize LLM for fallback only
        self.llm = None
        if self.use_llm_fallback:
            self._initialize_llm()

        logger.info(
            f"NLPProcessor initialized - Rasa: {self.rasa_agent is not None}, LLM Fallback: {self.llm is not None}"
        )

    def _initialize_rasa(self):
        """Initialize embedded Rasa agent"""
        try:

            model_path = Config.RASA_MODEL_PATH

            if not Path(model_path).exists():
                logger.error(f"Rasa model not found at: {model_path}")
                return

            # Load Rasa agent with NLU model only
            self.rasa_agent = Agent.load(model_path)
            logger.info(f"✅ Rasa NLU model loaded from: {model_path}")

        except ImportError as e:
            logger.error(f"Rasa not installed: {e}")
            logger.error("Install with: pip install rasa")
        except Exception as e:
            logger.error(f"Failed to load Rasa model: {e}")

    def _initialize_llm(self):
        """Initialize LLM for fallback only"""
        try:

            if not Config.OPENROUTER_API_KEY:
                logger.warning("OPENROUTER_API_KEY not set, LLM fallback disabled")
                return

            self.llm = ChatOpenAI(
                temperature=0.7,
                openai_api_key=Config.OPENROUTER_API_KEY,
                base_url="https://openrouter.ai/api/v1",
                model=Config.LLM_MODEL,
            )
            logger.info("✅ LLM initialized for fallback")

        except Exception as e:
            logger.error(f"Failed to initialize LLM: {e}")

    async def process_message(
        self, message: str, context: Dict[str, Any] = None
    ) -> Tuple[str, float, Dict]:
        """
        Process user message using Rasa NLU
        LLM is only used as fallback if Rasa fails
        """
        logger.info(f"Processing message: '{message}'")

        try:
            # Primary: Use Rasa NLU
            if self.rasa_agent:
                print("Using Rasa NLU for intent classification")
                result = await self._process_with_rasa(message, context)
                print(result)
                if (
                    result
                    and result.get("confidence", 0)
                    >= Config.INTENT_CONFIDENCE_THRESHOLD
                ):
                    logger.debug(f"✅ Rasa classified: {result}")
                    return (
                        result["intent"],
                        result["confidence"],
                        result.get("entities", {}),
                    )
                logger.debug(
                    f"⚠️ Rasa confidence too low ({result.get('confidence', 0):.2f})"
                )

            # Fallback: Use LLM only if Rasa fails
            if self.use_llm_fallback:
                logger.info("Using LLM fallback for intent classification")
                result = await self._process_with_llm_fallback(message, context)
                if result:
                    logger.info(f"✅ LLM fallback classified: {result}")
                    return result

        except Exception as e:
            logger.error(f"Processing error: {str(e)}")

        # Last resort: return general_question
        logger.warning("All NLU methods failed, returning general_question")
        return "general_question", 0.3, {}

    async def _process_with_rasa(
        self, message: str, context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Process message with embedded Rasa agent"""
        try:
            print(f"user message: {message}")
            # Ensure we await the parse_message call
            result = await self.rasa_agent.parse_message(message)
            print(f"rasa message: {result}")
            if not result:
                return None

            # Extract intent
            intent_data = result.get("intent", {})
            intent_name = intent_data.get("name", "general_question")
            confidence = intent_data.get("confidence", 0.0)

            # Extract entities
            entities = {}
            for entity in result.get("entities", []):
                entity_type = entity.get("entity")
                entity_value = entity.get("value")
                if entity_type and entity_value:
                    entities[entity_type] = entity_value

            print(
                f"Rasa result - Intent: {intent_name}, Confidence: {confidence:.2f}, Entities: {entities}"
            )

            # Apply context-aware corrections
            if context:
                intent_name, entities = self._apply_context_corrections(
                    message, intent_name, entities, context
                )

            return {
                "intent": intent_name,
                "confidence": confidence,
                "entities": entities,
            }

        except Exception as e:
            logger.error(f"Rasa processing error: {str(e)}")
            raise

    async def _process_with_llm_fallback(
        self, message: str, context: Dict[str, Any] = None
    ) -> Tuple[str, float, Dict]:
        """
        Use LLM only as fallback for intent classification when Rasa fails
        This should rarely be used in production
        """

        try:
            # Format context for prompt
            context_str = self._format_context(context) if context else ""

            # Create prompt
            prompt = ChatPromptTemplate.from_messages(
                [
                    (
                        "system",
                        """You are a restaurant chatbot assistant. Classify the user message into an intent and extract entities.
                        For one-word food-related queries, use browse_menu intent.
                        
                        Return ONLY a valid JSON object in this format (no other text):
                        {
                            "intent": "intent_name",
                            "confidence": 0.0,
                            "entities": {}
                        }""",
                    ),
                    ("user", f"{message}\n\nContext: {context_str}"),
                ]
            )

            # Get LLM response
            response = await self.llm.ainvoke(prompt.format_messages(message=message))
            response_text = (
                response.content if hasattr(response, "content") else str(response)
            )

            # Clean response text
            response_text = response_text.strip()
            if not response_text.startswith("{"):
                response_text = response_text[response_text.find("{") :]
            if not response_text.endswith("}"):
                response_text = response_text[: response_text.rfind("}") + 1]

            # Parse JSON response
            try:
                result = json.loads(response_text)
                return (
                    result.get(
                        "intent", Config.ITENT_VARIATIONS.BROWSE_MENU.value
                    ),  # Default to browse_menu for food queries
                    result.get("confidence", 0.4),
                    result.get("entities", {}),
                )
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse LLM response as JSON: {e}")
                return (
                    Config.ITENT_VARIATIONS.BROWSE_MENU.value,
                    0.3,
                    {},
                )  # Default to browse_menu

        except Exception as e:
            logger.error(f"LLM fallback error: {str(e)}")
            return (
                Config.ITENT_VARIATIONS.BROWSE_MENU.value,
                0.3,
                {},
            )  # Default to browse_menu

    def _apply_context_corrections(
        self,
        message: str,
        intent: str,
        entities: Dict[str, Any],
        context: Dict[str, Any],
    ) -> tuple:
        """Apply context-aware corrections to intent/entities"""

        msg_lower = message.lower().strip()

        # Handle single-word food queries
        if len(msg_lower.split()) == 1 and any(
            word in msg_lower
            for word in ["food", "meal", "dish", "eat", "cuisine", "plat", "menu"]
        ):
            logger.info("🔧 Context correction: single food word → browse_menu")
            return Config.ITENT_VARIATIONS.BROWSE_MENU.value, entities

        # Fix: Browse/search intents that get low confidence
        if any(
            word in msg_lower
            for word in ["show", "see", "display", "list", "propose", "suggest"]
        ):
            if not entities.get("food_name"):
                logger.info("🔧 Context correction: low confidence → browse_menu")
                return Config.ITENT_VARIATIONS.BROWSE_MENU.value, entities
            else:
                logger.info(
                    "🔧 Context correction: low confidence → search_by_food_name"
                )
                return "search_by_food_name", entities

        # Fix: "other items" / "more items" should be browse, not add_to_cart
        if intent == "add_to_cart":
            if any(
                word in msg_lower
                for word in ["other", "more", "another", "different", "else"]
            ):
                if not entities.get("food_name"):  # No specific food mentioned
                    logger.info(
                        "🔧 Context correction: add_to_cart → browse_menu (user wants to see more)"
                    )
                    intent = Config.ITENT_VARIATIONS.BROWSE_MENU.value
                    entities = {}

        # Fix: "show me X" should be search/browse, not add
        if intent == "add_to_cart":
            if any(
                word in msg_lower for word in ["show", "see", "display", "list", "what"]
            ):
                logger.info(
                    "🔧 Context correction: add_to_cart → search_menu (user browsing)"
                )
                intent = Config.ITENT_VARIATIONS.BROWSE_MENU.value

        # Enhance entities from context
        if context.get("last_restaurant") and not entities.get("restaurant_name"):
            entities["restaurant_name"] = context["last_restaurant"]

        return intent, entities

    def _format_context(self, context: Dict) -> str:
        """Format context for LLM prompt"""
        if not context:
            return ""
        return f"\nContext: {context}"
