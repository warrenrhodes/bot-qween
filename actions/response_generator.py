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
                    template="""You are an NLP friendly for a food ordering chatbot.
                    
                    User said: {user_message}
                    Intent: {intent}
                    Session State: {session_state}
                    Data: {data}
                    
                    Generate a natural, helpful response. Be conversational and friendly.
                    If showing menu items, format nicely with emojis.
                    Keep responses concise but informative.
                    If intent is "add_to_cart_success", suggest other related items or ask if user wants to add anything else in a natural way.
                    If intent is "view_cart" and user previously said "no" or indicated they're done adding items,
                    transition naturally to asking for checkout information like name and phone number.""",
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
