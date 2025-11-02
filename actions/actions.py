from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher
from data.fake_data import BRAND_TO_ID, fake_data

class ActionBrowseMenu(Action):
    def name(self) -> Text:
        return "action_browse_menu"

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:

        restaurant_name = tracker.get_slot("current_restaurant")
        if not restaurant_name:
            dispatcher.utter_message(text="❌ Aucun restaurant détecté. Dites par exemple : 'menu de VIP'.")
            return []

        # Normalisation : on compare en minuscules
        restaurant_name_lower = restaurant_name.strip().lower()
        matched_brand = None
        for brand in BRAND_TO_ID:
            if brand.lower() == restaurant_name_lower:
                matched_brand = brand
                break

        if not matched_brand:
            dispatcher.utter_message(
                text=f"🚫 Désolé, je ne connais pas le restaurant '{restaurant_name}'. Voici ceux disponibles : {', '.join(BRAND_TO_ID.keys())}."
            )
            return []

        rest_id = BRAND_TO_ID[matched_brand]
        restaurant = fake_data["restaurants"][rest_id]

        if available_items := [
            item
            for item in restaurant["menuItems"].values()
            if item.get("isAvailable", False)
        ]:
            menu_text = f"📋 **Menu de {matched_brand}** :\n\n"
            for item in available_items:
                name = item["foodName"]
                price = item["priceInXAF"]
                desc = item.get("shortDescription", "Pas de description")
                menu_text += f"• **{name}** - {price} XAF\n  _{desc}_\n\n"
            dispatcher.utter_message(text=menu_text)

        else:
            dispatcher.utter_message(
                text=f"📭 Le restaurant {matched_brand} n'a aucun plat disponible pour le moment."
            )
        return []