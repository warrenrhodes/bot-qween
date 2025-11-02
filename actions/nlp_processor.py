import logging
import re
from typing import Any, Dict, List, Optional

import requests
from langchain.output_parsers import PydanticOutputParser
from langchain.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from config.config import Config

logger = logging.getLogger(__name__)


class IntentClassification:
    def __init__(self, intent: str, entities: Dict[str, Any], confidence: float):
        self.intent = intent
        self.entities = entities
        self.confidence = confidence


class NLPProcessor:
    def __init__(self):
        self.use_rasa = Config.USE_RASA
        self.rasa_url = Config.RASA_SERVER_URL

        self.use_openai = False

        self.llm = ChatOpenAI(
            temperature=0.7,
            openai_api_key=Config.OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
        )
        self.use_openai = True
        logger.info("OpenAI initialized")

    def process_message(
        self, message: str, context: Dict[str, Any] = None
    ) -> IntentClassification:
        logger.info(f"Processing: '{message}'")

        if self.use_rasa:
            result = self._process_with_rasa(message)
            if result and result.confidence > 0.6:
                logger.info(f"Rasa: {result.intent} ({result.confidence})")
                return result

        if self.use_openai:
            try:
                result = self._process_with_openai(message, context)
                logger.info(f"OpenAI: {result.intent}")
                return result
            except Exception as e:
                logger.error(f"OpenAI error: {e}")

        result = self._process_with_rules(message)
        logger.info(f"Rules: {result.intent}")
        return result

    def _process_with_rasa(self, message: str) -> Optional[IntentClassification]:
        try:
            response = requests.post(
                f"{self.rasa_url}/model/parse", json={"text": message}, timeout=5
            )

            if response.status_code == 200:
                data = response.json()
                intent = data.get("intent", {}).get("name", "general_question")
                confidence = data.get("intent", {}).get("confidence", 0.0)

                entities = {}
                for entity in data.get("entities", []):
                    entities[entity["entity"]] = entity["value"]

                return IntentClassification(intent, entities, confidence)
        except requests.exceptions.ConnectionError:
            logger.warning(f"Cannot connect to Rasa at {self.rasa_url}")
        except Exception as e:
            logger.error(f"Rasa error: {e}")

        return None

    def _process_with_openai(
        self, message: str, context: Dict[str, Any]
    ) -> IntentClassification:
        import json

        from langchain.prompts import ChatPromptTemplate

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    """Analyze and respond with JSON only:
            {{"intent": "intent_name", "entities": {{}}, "confidence": 0.95}}
            
            Intents: greeting, browse_restaurants, browse_menu, browse_by_category, browse_by_cuisine,
            search_menu, search_with_dietary_preference, search_by_price, search_specific_dish,
            ask_suggestion, ask_restaurant_info, ask_delivery_options, ask_cooking_time,
            ask_total, add_to_cart, view_cart, remove_from_cart, checkout, complaint, escalate_to_human,
            affirm, deny, thank, goodbye, general_question
            
            Entities: food_name, price_range, dietary_preference, quantity, cuisine_type, restaurant_name""",
                ),
                ("user", "{message}"),
            ]
        )

        response = self.llm.invoke(prompt.format_messages(message=message))

        try:
            result = json.loads(response.content)
            return IntentClassification(
                result.get("intent", "general_question"),
                result.get("entities", {}),
                result.get("confidence", 0.7),
            )
        except:
            return self._process_with_rules(message)

    def _process_with_rules(self, message: str) -> IntentClassification:
        msg_lower = message.lower().strip()
        entities = {}

        # Greetings
        if any(
            w in msg_lower
            for w in ["hi", "hello", "hey", "bonjour", "salut", "start", "bsr", "bjr"]
        ):
            return IntentClassification("greeting", {}, 0.9)

        # Browse restaurants
        if any(
            p in msg_lower
            for p in [
                "show restaurant",
                "list restaurant",
                "which restaurant",
                "quels restaurants",
            ]
        ):
            return IntentClassification("browse_restaurants", {}, 0.85)

        # Browse menu
        if any(w in msg_lower for w in ["menu", "carte", "what do you have"]):
            return IntentClassification("browse_menu", {}, 0.85)

        # View cart
        if any(w in msg_lower for w in ["cart", "basket", "panier", "my order"]):
            return IntentClassification("view_cart", {}, 0.85)

        # Checkout
        if any(
            p in msg_lower
            for p in [
                "checkout",
                "proceed",
                "complete order",
                "ready to order",
                "place order",
            ]
        ):
            return IntentClassification("checkout", {}, 0.85)

        # Complaints
        if any(
            w in msg_lower
            for w in [
                "wrong",
                "problem",
                "issue",
                "complaint",
                "refund",
                "cold",
                "late",
            ]
        ):
            return IntentClassification("complaint", entities, 0.8)

        # Escalate
        if any(
            p in msg_lower for p in ["speak to someone", "human", "agent", "support"]
        ):
            return IntentClassification("escalate_to_human", {}, 0.85)

        # Thank/Goodbye
        if any(w in msg_lower for w in ["thanks", "thank you", "merci"]):
            return IntentClassification("thank", {}, 0.9)
        if any(w in msg_lower for w in ["bye", "goodbye", "au revoir"]):
            return IntentClassification("goodbye", {}, 0.9)

        # Yes/No
        if msg_lower in ["yes", "yeah", "yep", "oui", "ok", "okay"]:
            return IntentClassification("affirm", {}, 0.95)
        if msg_lower in ["no", "nope", "non"]:
            return IntentClassification("deny", {}, 0.95)

        # Extract entities
        price_match = re.search(r"(?:under|less than|moins de)\s*(\d+)", msg_lower)
        if price_match:
            entities["price_range"] = int(price_match.group(1))

        if "vegetarian" in msg_lower or "végétarien" in msg_lower:
            entities["dietary_preference"] = "vegetarian"
        if "vegan" in msg_lower:
            entities["dietary_preference"] = "vegan"

        qty_match = re.search(r"(\d+)\s*(?:x\s*)?(\w+)", msg_lower)
        if qty_match:
            entities["quantity"] = int(qty_match.group(1))
            if qty_match.group(2) not in ["xaf", "francs"]:
                entities["food_name"] = qty_match.group(2)

        food_keywords = [
            "pizza",
            "koki",
            "gambas",
            "ogbono",
            "okok",
            "legumes",
            "beignet",
            "ndole",
            "eru",
        ]
        for food in food_keywords:
            if food in msg_lower:
                entities["food_name"] = food
                break

        cuisine_keywords = [
            "cameroonian",
            "camerounaise",
            "italian",
            "italien",
            "continental",
            "british",
        ]
        for cuisine in cuisine_keywords:
            if cuisine in msg_lower:
                entities["cuisine_type"] = cuisine
                break

        # Intent classification with entities
        if any(
            p in msg_lower
            for p in ["recommend", "suggestion", "what's good", "best", "spécialité"]
        ):
            return IntentClassification("ask_suggestion", entities, 0.8)

        if entities.get("cuisine_type") and not entities.get("food_name"):
            return IntentClassification("browse_by_cuisine", entities, 0.7)

        if entities.get("dietary_preference") and not entities.get("food_name"):
            return IntentClassification("search_with_dietary_preference", entities, 0.7)

        if any(
            w in msg_lower for w in ["deliver", "delivery", "livraison", "takeaway"]
        ):
            return IntentClassification("ask_delivery_options", entities, 0.8)

        if any(
            p in msg_lower for p in ["how long", "cooking time", "temps de préparation"]
        ):
            return IntentClassification("ask_cooking_time", entities, 0.8)

        if any(
            p in msg_lower for p in ["total", "how much", "cost", "price", "combien"]
        ):
            return IntentClassification("ask_total", entities, 0.8)

        if any(w in msg_lower for w in ["remove", "delete", "supprimer", "enlever"]):
            if "everything" in msg_lower or "clear" in msg_lower:
                entities["clear_all"] = True
            return IntentClassification("remove_from_cart", entities, 0.75)

        if any(
            w in msg_lower for w in ["add", "i want", "je veux", "ajouter"]
        ) and entities.get("food_name"):
            return IntentClassification("add_to_cart", entities, 0.75)

        if entities.get("food_name") and any(
            w in msg_lower for w in ["have", "show", "vous avez"]
        ):
            return IntentClassification("search_specific_dish", entities, 0.7)

        if any(w in msg_lower for w in ["show", "see", "find", "search", "montrer"]):
            return IntentClassification("search_menu", entities, 0.6)

        return IntentClassification("general_question", entities, 0.5)
