# from config.logger import get_logger
# from typing import Any, Dict, List, Text

# from rasa_sdk import Action, Tracker
# from rasa_sdk.events import SlotSet
# from rasa_sdk.executor import CollectingDispatcher

# # Import your existing services
# from actions.cart_service import CartService
# from actions.intent_handler import IntentHandler
# from actions.order_service import OrderService
# from actions.response_generator import ResponseGenerator
# from database.database import Database
# from database.models import UserSession
# from session.session_manager import SessionManager

# logger = get_logger(__name__)

# # Initialize shared services (singleton pattern)
# _database = None
# _cart_service = None
# _order_service = None
# _response_generator = None
# _intent_handler = None
# _session_manager = None


# def get_services():
#     """Initialize services once and reuse them"""
#     global _database, _cart_service, _order_service, _response_generator, _intent_handler, _session_manager

#     if _database is None:
#         _database = Database()
#         _cart_service = CartService(_database)
#         _order_service = OrderService(_cart_service)
#         _response_generator = ResponseGenerator()
#         _intent_handler = IntentHandler(
#             _database, _cart_service, _order_service, _response_generator
#         )
#         _session_manager = SessionManager()
#         logger.info("Rasa custom actions services initialized")

#     return (
#         _database,
#         _cart_service,
#         _order_service,
#         _response_generator,
#         _intent_handler,
#         _session_manager,
#     )


# class ActionHandleIntent(Action):
#     """
#     Generic action that handles all intents by delegating to IntentHandler.
#     Rasa detects the intent, this action processes it and uses LLM for response generation.
#     """

#     def name(self) -> Text:
#         return "action_handle_intent"

#     def run(
#         self,
#         dispatcher: CollectingDispatcher,
#         tracker: Tracker,
#         domain: Dict[Text, Any],
#     ) -> List[Dict[Text, Any]]:

#         # Get services
#         (
#             db,
#             cart_service,
#             order_service,
#             response_gen,
#             intent_handler,
#             session_manager,
#         ) = get_services()

#         # Get user information
#         user_id = tracker.sender_id
#         latest_message = tracker.latest_message
#         intent = latest_message.get("intent", {}).get("name", "general_question")
#         entities_list = latest_message.get("entities", [])
#         message_text = latest_message.get("text", "")

#         # Convert entities list to dict
#         entities = {}
#         for entity in entities_list:
#             entity_name = entity["entity"]
#             entity_value = entity["value"]

#             if entity_name in entities:
#                 if not isinstance(entities[entity_name], list):
#                     entities[entity_name] = [entities[entity_name]]
#                 entities[entity_name].append(entity_value)
#             else:
#                 entities[entity_name] = entity_value

#         logger.info(f"Rasa detected intent: {intent}, entities: {entities}")

#         # Get or create session
#         session = session_manager.get_session(user_id)
#         if not session:
#             session = UserSession(user_id=user_id)
#             session_manager.create_session(session)

#         # Handle the intent using your existing IntentHandler
#         try:
#             response = intent_handler.handle(intent, entities, session, message_text)
#             dispatcher.utter_message(text=response)

#             # Update session in manager
#             session_manager.update_session(session)

#         except Exception as e:
#             logger.error(f"Error handling intent: {e}", exc_info=True)
#             dispatcher.utter_message(
#                 text="I apologize, but I encountered an error. Please try again or contact support."
#             )

#         return []


# class ActionGreet(Action):
#     """Handle greeting intent"""

#     def name(self) -> Text:
#         return "action_greet"

#     def run(
#         self,
#         dispatcher: CollectingDispatcher,
#         tracker: Tracker,
#         domain: Dict[Text, Any],
#     ) -> List[Dict[Text, Any]]:

#         db, _, _, response_gen, _, session_manager = get_services()
#         user_id = tracker.sender_id
#         message_text = tracker.latest_message.get("text", "")

#         # Get or create session
#         session = session_manager.get_session(user_id)
#         if not session:
#             session = UserSession(user_id=user_id)
#             session_manager.create_session(session)

#         session.state = "BROWSING"

#         # Prepare data for response generation
#         data = {
#             "restaurant_count": len(db.get_all_restaurants()),
#             "available_cuisines": list(
#                 {
#                     cuisine
#                     for rest in db.get_all_restaurants().values()
#                     for cuisine in rest.get("cuisineType", [])
#                 }
#             ),
#         }

#         # Generate natural response using LLM
#         response = response_gen.generate_response(
#             "greeting", data, message_text, session.state
#         )

#         dispatcher.utter_message(text=response)
#         session_manager.update_session(session)

#         return []


# class ActionSearchMenu(Action):
#     """Handle menu search intent"""

#     def name(self) -> Text:
#         return "action_search_menu"

#     def run(
#         self,
#         dispatcher: CollectingDispatcher,
#         tracker: Tracker,
#         domain: Dict[Text, Any],
#     ) -> List[Dict[Text, Any]]:

#         db, _, _, response_gen, _, session_manager = get_services()
#         user_id = tracker.sender_id
#         message_text = tracker.latest_message.get("text", "")
#         entities_list = tracker.latest_message.get("entities", [])

#         # Convert entities
#         entities = {}
#         for entity in entities_list:
#             entities[entity["entity"]] = entity["value"]

#         # Get session
#         session = session_manager.get_session(user_id)
#         if not session:
#             session = UserSession(user_id=user_id)
#             session_manager.create_session(session)

#         # Build search filters
#         filters = {}
#         if entities.get("dietary_preference"):
#             if "vegetarian" in entities["dietary_preference"].lower():
#                 filters["vegetarian"] = True

#         if entities.get("price_range"):
#             filters["max_price"] = entities["price_range"]

#         if entities.get("food_name"):
#             filters["food_name"] = entities["food_name"]

#         if entities.get("cuisine_type"):
#             filters["cuisine"] = entities["cuisine_type"]

#         # Search items
#         items = db.search_menu_items(**filters)

#         data = {
#             "items": items[:10],
#             "total_found": len(items),
#             "filters_applied": filters,
#         }

#         # Generate response using LLM
#         response = response_gen.generate_response(
#             "search_menu", data, message_text, session.state
#         )

#         dispatcher.utter_message(text=response)
#         session_manager.update_session(session)

#         return []


# class ActionBrowseMenu(Action):
#     """Handle menu browsing intent"""

#     def name(self) -> Text:
#         return "action_browse_menu"

#     def run(
#         self,
#         dispatcher: CollectingDispatcher,
#         tracker: Tracker,
#         domain: Dict[Text, Any],
#     ) -> List[Dict[Text, Any]]:

#         db, _, _, response_gen, _, session_manager = get_services()
#         user_id = tracker.sender_id
#         message_text = tracker.latest_message.get("text", "")
#         entities_list = tracker.latest_message.get("entities", [])

#         # Convert entities
#         entities = {}
#         for entity in entities_list:
#             entities[entity["entity"]] = entity["value"]

#         # Get session
#         session = session_manager.get_session(user_id)
#         if not session:
#             session = UserSession(user_id=user_id)
#             session_manager.create_session(session)

#         # Get restaurant name
#         restaurant_name = entities.get("restaurant_name")

#         if not restaurant_name:
#             dispatcher.utter_message(
#                 text="❌ Aucun restaurant détecté. Dites par exemple : 'menu de VIP'."
#             )
#             return []

#         # Normalisation : on compare en minuscules
#         restaurant_name_lower = restaurant_name.strip().lower()
#         matched_brand = None
#         for brand in db.get_all_restaurants().keys():
#             if brand.lower() == restaurant_name_lower:
#                 matched_brand = brand
#                 break

#         if not matched_brand:
#             dispatcher.utter_message(
#                 text=f"🚫 Désolé, je ne connais pas le restaurant '{restaurant_name}'. Voici ceux disponibles : {', '.join(db.get_all_restaurants().keys())}."
#             )
#             return []

#         # Get menu items
#         menu_items = db.get_menu_items(matched_brand)

#         # Prepare data for response generation
#         data = {
#             "menu_items": menu_items,
#         }

#         # Generate response using LLM
#         response = response_gen.generate_response(
#             "browse_menu", data, message_text, session.state
#         )

#         dispatcher.utter_message(text=response)
#         session_manager.update_session(session)

#         return []


# class ActionValidateName(Action):
#     """Validate and process user's name"""

#     def name(self) -> Text:
#         return "action_validate_name"

#     def run(
#         self,
#         dispatcher: CollectingDispatcher,
#         tracker: Tracker,
#         domain: Dict[Text, Any],
#     ) -> List[Dict[Text, Any]]:

#         name = next(tracker.get_latest_entity_values("name"), None)

#         if not name:
#             dispatcher.utter_message(
#                 "Je n'ai pas bien compris votre nom. Pourriez-vous le répéter, s'il vous plaît ?"
#             )
#             return []

#         if len(name) < 2:
#             dispatcher.utter_message("Veuillez fournir votre nom complet.")
#             return []

#         return [SlotSet("user_name", name)]


# class ActionSaveUserName(Action):
#     """Save the validated user name for the session"""

#     def name(self) -> Text:
#         return "action_save_user_name"

#     def run(
#         self,
#         dispatcher: CollectingDispatcher,
#         tracker: Tracker,
#         domain: Dict[Text, Any],
#     ) -> List[Dict[Text, Any]]:

#         name = tracker.get_slot("user_name")
#         # Add any additional logic to save the name to your database
#         return []
