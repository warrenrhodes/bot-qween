from typing import Any, Dict, List, Optional

from config.config import Config
from config.logger import get_logger
from utils.text_utils import fuzzy_match

logger = get_logger(__name__)


class Database:
    """Database abstraction layer"""

    def __init__(self):
        self.data = {
            "restaurants": {
                "7hny7F0iawtClOTuebKd": {
                    "averageCookingTimeInMinutes": {"max": 45, "min": 20},
                    "brandName": "VIP",
                    "contacts": {
                        "phoneNumbers": ["+23765941866", "+15145735543"],
                        "socials": {
                            "linkedIn": [
                                "https://www.linkedin.com/company/spreeloop-sarl/?viewAsMember=True"
                            ]
                        },
                        "website": "spreeloop.com",
                    },
                    "cuisineType": ["Continental", "Cameroonian", "Italian"],
                    "description": "Restaurant with lot of pots at Royal Palace.",
                    "managersIds": ["/users/users_1"],
                    "numberOfReviews": 5,
                    "orderOptions": ["takeAway", "dineIn", "delivery"],
                    "rating": 4.5,
                    "menuItems": {
                        "ndgFbkdlSdjjC71idxR9": {
                            "cookingTimeInMinutes": {"max": 25, "min": 15},
                            "foodName": "koki",
                            "shortDescription": "koki chaud avec banane nutritious white soup.",
                            "foodType": "Cameroon",
                            "numberOfPerson": 1,
                            "priceInXAF": 2500,
                            "packageFee": 200,
                            "isVegetarian": True,
                            "isAvailable": False,
                        },
                        "Tlg82BkC9w9qelbneC9W": {
                            "cookingTimeInMinutes": {"max": 35, "min": 20},
                            "foodName": "Over the phone order",
                            "shortDescription": "Over the phone order beef, and chicken available.",
                            "foodType": "Pizza",
                            "imagePath": "legume_saute.jpg",
                            "numberOfPerson": 2,
                            "priceInXAF": 1000,
                            "packageFee": 350,
                            "isVegetarian": False,
                            "isAvailable": True,
                        },
                    },
                    "reviews": {
                        "reviews_1": {
                            "note": 5,
                            "review": "Good restaurant",
                            "userPath": "/users/users_2",
                        },
                        "reviews_2": {
                            "note": 4,
                            "review": "Good restaurant",
                            "userPath": "/users/users_1",
                        },
                    },
                    "isActive": True,
                },
                "Go3VDfYdlxFOAZ3ybM62": {
                    "averageCookingTimeInMinutes": {"max": 30, "min": 20},
                    "brandName": "Spreeloop Restauration",
                    "contacts": {
                        "phoneNumbers": ["+23765941866", "+15145735543"],
                        "socials": {
                            "facebook": ["https://www.facebook.com/spreeloop-sarl"]
                        },
                        "website": "spreeloop.com",
                    },
                    "cuisineType": ["Italian"],
                    "description": "Restaurant",
                    "managersIds": ["users/users_1"],
                    "numberOfReviews": 2,
                    "orderOptions": ["dineIn"],
                    "rating": 3.8,
                    "menuItems": {
                        "JNDOYGmbEbzwqHvRtAsl": {
                            "cookingTimeInMinutes": {"max": 25, "min": 15},
                            "foodName": "Ogbono",
                            "shortDescription": "La sauce ogbono l'authentique l'original sortant tout droit du Nigeria fries or bread.",
                            "foodType": "Cameroon",
                            "imagePath": "bhb.jpg",
                            "numberOfPerson": 1,
                            "priceInXAF": 2500,
                            "packageFee": 0,
                            "isVegetarian": True,
                            "isAvailable": False,
                        },
                        "Q7G3PcgRtprzlRIHkB6W": {
                            "cookingTimeInMinutes": {"max": 35, "min": 20},
                            "foodName": "Gambas",
                            "shortDescription": "Gambas de crevette fait avec amour et avec le savoir faire Camerounais fries or bread.",
                            "foodType": "Cameroon",
                            "imagePath": "mouton_grille.jpg",
                            "numberOfPerson": 2,
                            "priceInXAF": 4500,
                            "packageFee": 3000,
                            "isVegetarian": False,
                            "isAvailable": True,
                        },
                    },
                    "reviews": {
                        "reviews_1": {
                            "note": 4,
                            "review": "Good restaurant",
                            "userPath": "/users/users_2",
                        },
                        "reviews_2": {
                            "note": 2,
                            "review": "Too bad",
                            "userPath": "/users/users_1",
                        },
                    },
                    "isActive": True,
                },
                "Ba4YqVo1dkcUjmoJd9vP": {
                    "brandName": "Italian Dream",
                    "contacts": {"phoneNumbers": ["+23765941866", "+15145735543"]},
                    "cuisineType": ["British"],
                    "description": "Restaurant with good pizza",
                    "managersIds": ["users/users_1"],
                    "numberOfReviews": 2,
                    "orderOptions": ["takeAway", "delivery"],
                    "rating": 2.8,
                    "menuItems": {
                        "QWuZAM2tNHtUeeKgwOmj": {
                            "cookingTimeInMinutes": {"max": 25, "min": 15},
                            "foodName": "Pizza",
                            "foodType": "Breakfast",
                            "imagePath": "brochettes.jpg",
                            "numberOfPerson": 1,
                            "priceInXAF": 5000,
                            "packageFee": 500,
                            "isVegetarian": True,
                            "isAvailable": True,
                        },
                        "bbDHm2J7n34oreLr2apJ": {
                            "cookingTimeInMinutes": {"max": 35, "min": 20},
                            "foodName": "O'kok",
                            "foodType": "Cameroon",
                            "imagePath": "okok.jpg",
                            "numberOfPerson": 2,
                            "priceInXAF": 1050,
                            "packageFee": 500,
                            "isVegetarian": False,
                            "isAvailable": True,
                        },
                        "kXf9P5IsRjaogjyNDKJT": {
                            "cookingTimeInMinutes": {"max": 25, "min": 15},
                            "foodName": "Beignet Haricot Bouillie",
                            "shortDescription": "Banana flour, served with beans and a very nutritious white soup.",
                            "foodType": "Cameroon",
                            "numberOfPerson": 1,
                            "priceInXAF": 250,
                            "packageFee": 100,
                            "isVegetarian": True,
                            "isAvailable": True,
                        },
                        "upmdQm6gVO4MXhmhxxO5": {
                            "cookingTimeInMinutes": {"max": 35, "min": 20},
                            "foodName": "Legumes Saute",
                            "shortDescription": "Legumes Saute beef, and chicken available.",
                            "foodType": "Cameroon",
                            "imagePath": "legume_saute.jpg",
                            "numberOfPerson": 2,
                            "priceInXAF": 1000,
                            "packageFee": 250,
                            "isVegetarian": False,
                            "isAvailable": True,
                        },
                    },
                    "reviews": {
                        "reviews_1": {
                            "note": 4,
                            "review": "Good restaurant",
                            "userPath": "/users/users_2",
                        },
                        "reviews_2": {
                            "note": 2,
                            "review": "Too bad",
                            "userPath": "/users/users_1",
                        },
                    },
                    "isActive": True,
                },
            }
        }
        logger.info("Database initialized")

    def get_all_restaurants(self) -> Dict[str, Any]:
        """Get all active restaurants"""
        return {k: v for k, v in self.data["restaurants"].items() if v.get("isActive")}

    def get_restaurant(self, restaurant_id: str) -> Optional[Dict[str, Any]]:
        """Get restaurant by ID"""
        return self.data["restaurants"].get(restaurant_id)

    def search_menu_items(self, **filters) -> List[Dict[str, Any]]:
        """Search menu items with filters"""
        logger.info(f"Searching with filters: {filters}")
        results = []

        vegetarian = filters.get("vegetarian")
        max_price = filters.get("max_price")
        cuisine = filters.get("cuisine")
        food_name = filters.get("food_name")
        food_type = filters.get("food_type")  # New filter for individual item foodType

        for rest_id, restaurant in self.get_all_restaurants().items():
            for item_id, item in restaurant.get("menuItems", {}).items():
                if not item.get("isAvailable"):
                    continue

                if vegetarian is not None and item.get("isVegetarian") != vegetarian:
                    continue

                if max_price and item["priceInXAF"] > max_price:
                    continue

                # Filter by restaurant cuisine type (if specified)
                if cuisine and not any(
                    fuzzy_match(cuisine, c, Config.FUZZY_MATCH_THRESHOLD)
                    for c in restaurant.get("cuisineType", [])
                ):
                    continue

                # Filter by individual item foodType (if specified)
                if food_type and not fuzzy_match(
                    food_type, item.get("foodType", ""), Config.FUZZY_MATCH_THRESHOLD
                ):
                    continue

                if food_name and not fuzzy_match(
                    food_name, item["foodName"], Config.FUZZY_MATCH_THRESHOLD
                ):
                    continue

                results.append(
                    {
                        "restaurant_id": rest_id,
                        "restaurant_name": restaurant["brandName"],
                        "item_id": item_id,
                        "item": item,
                    }
                )

        logger.info(f"Found {len(results)} items")
        return results
