import json
import logging
from typing import Any, Dict

from langchain.prompts import PromptTemplate
from langchain_openai import ChatOpenAI

from config.config import Config

logger = logging.getLogger(__name__)


class ResponseGenerator:
    def __init__(self):
        self.llm = ChatOpenAI(
            temperature=0.7,
            openai_api_key=Config.OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
        )
        self.use_openai = True
        logger.info("ResponseGenerator with OpenAI")

    def generate_response(
        self,
        intent: str,
        data: Dict[str, Any],
        user_message: str,
        session_state: str = "BROWSING",
    ) -> str:
        logger.info(f"Generating response for: {intent}")

        if self.use_openai:
            try:

                prompt = PromptTemplate(
                    input_variables=["intent", "data", "user_message", "session_state"],
                    template="""You are a friendly food ordering chatbot. Your goal is to provide a natural, conversational experience while following specific conversation flow rules.

                        CONVERSATION FLOW RULES:
                        1. When user adds items to cart and says "no" or indicates they're done, IMMEDIATELY transition to checkout by asking for phone number first
                        2. Phone number is REQUIRED for delivery contact and mobile payment - explain this if questioned
                        3. If user refuses to provide phone number, politely explain we cannot proceed and reset to browsing state
                        4. Checkout sequence must be: Phone → Address → Payment Method → Payment Number → Confirmation
                        5. Never skip required data collection - it's essential for the service
                        6. If user questions why information is needed, provide clear, helpful explanations
                        7. For cuisine searches, ONLY show the actual menu items provided in the data - do not invent or hallucinate items
                        8. When showing menu items, use the exact names, prices, and descriptions from the provided data

                        CURRENT CONTEXT:
                        - User said: {user_message}
                        - Intent: {intent}
                        - Session State: {session_state}
                        - Data: {data}

                        RESPONSE GUIDELINES:
                        - Be conversational and friendly with appropriate emojis
                        - Keep responses concise but informative
                        - For menu items from data, format with emojis and show exact prices from the data
                        - NEVER invent menu items - only use what's provided in the data
                        - Display ALL items provided in the data, regardless of availability status
                        - After successful cart additions, naturally ask if they want to add more or checkout
                        - Handle refusals gracefully but firmly for required information
                        - Use natural transitions between conversation states

                        Generate a response that follows these rules and feels natural.""",
                )

                response = self.llm.invoke(
                    prompt.format(
                        intent=intent,
                        data=json.dumps(data, indent=2),
                        user_message=user_message,
                        session_state=session_state,
                    )
                )
                response_text = response.content
                logger.debug(f"Generated: {response_text[:100]}...")
                return response_text
            except Exception as e:
                logger.error(f"OpenAI generation error: {e}")

        # Fallback to templates
        return self._template_response(intent, data)

    def _template_response(self, intent: str, data: Dict[str, Any]) -> str:
        """Template-based responses as fallback"""
        templates = {
            "greeting": "Welcome! 🍽️ I can help you order food. Try: 'show menu', 'vegetarian options', or 'restaurants'",
            "goodbye": "Goodbye! Come back when you're hungry! 👋",
            "thank": "You're welcome! 😊 Anything else?",
            "affirm": "Great! Proceeding...",
            "deny": "No problem! Let me know if you need anything.",
        }

        return templates.get(intent, "How can I help you?")
