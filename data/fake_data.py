# data/fake_data.py

fake_data = {
    "restaurants": {
        "7hny7F0iawtClOTuebKd": {
            "brandName": "VIP",
            "isActive": True,
            "menuItems": {
                "ndgFbkdlSdjjC71idxR9": {
                    "foodName": "koki",
                    "shortDescription": "koki chaud avec banane",
                    "priceInXAF": 2500,
                    "isAvailable": False,
                },
                "Tlg82BkC9w9qelbneC9W": {
                    "foodName": "Over the phone order",
                    "shortDescription": "beef, and chicken available.",
                    "priceInXAF": 1000,
                    "isAvailable": True,
                },
            },
        },
        "Go3VDfYdlxFOAZ3ybM62": {
            "brandName": "Spreeloop Restauration",
            "isActive": True,
            "menuItems": {
                "JNDOYGmbEbzwqHvRtAsl": {
                    "foodName": "Ogbono",
                    "shortDescription": "La sauce ogbono l'authentique...",
                    "priceInXAF": 2500,
                    "isAvailable": False,
                },
                "Q7G3PcgRtprzlRIHkB6W": {
                    "foodName": "Gambas",
                    "shortDescription": "Gambas de crevette fait avec amour...",
                    "priceInXAF": 4500,
                    "isAvailable": True,
                },
            },
        },
        "Ba4YqVo1dkcUjmoJd9vP": {
            "brandName": "Italian Dream",
            "isActive": True,
            "menuItems": {
                "QWuZAM2tNHtUeeKgwOmj": {
                    "foodName": "Pizza",
                    "shortDescription": "Restaurant with good pizza",
                    "priceInXAF": 5000,
                    "isAvailable": True,
                },
                "bbDHm2J7n34oreLr2apJ": {
                    "foodName": "O'kok",
                    "shortDescription": "Banana flour with beans...",
                    "priceInXAF": 1050,
                    "isAvailable": True,
                },
                "kXf9P5IsRjaogjyNDKJT": {
                    "foodName": "Beignet Haricot Bouillie",
                    "shortDescription": "Banana flour, served with beans...",
                    "priceInXAF": 250,
                    "isAvailable": True,
                },
                "upmdQm6gVO4MXhmhxxO5": {
                    "foodName": "Legumes Saute",
                    "shortDescription": "Legumes Saute with beef or chicken.",
                    "priceInXAF": 1000,
                    "isAvailable": True,
                },
            },
        },
    }
}

# Helper: map brandName → restaurant ID
BRAND_TO_ID = {
    rest_data["brandName"]: rest_id
    for rest_id, rest_data in fake_data["restaurants"].items()
    if rest_data.get("isActive", False)
}