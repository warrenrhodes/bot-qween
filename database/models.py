from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any

@dataclass
class CartItem:
    menu_item_id: str
    food_name: str
    quantity: int = 1

@dataclass
class RestaurantCart:
    restaurant_id: str
    restaurant_name: str
    menu_items: List[CartItem] = field(default_factory=list)

@dataclass
class UserSession:
    user_id: str
    state: str = "INITIAL"
    cart: List[RestaurantCart] = field(default_factory=list)
    user_name: Optional[str] = None
    user_number: Optional[str] = None
    delivery_address: Optional[str] = None
    payment_method: Optional[str] = None
    payment_number: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)
    
    def to_order_dict(self, total_price: float) -> Dict[str, Any]:
        return {
            "userName": self.user_name,
            "userNumber": self.user_number,
            "orders": [
                {
                    "restaurantName": rc.restaurant_name,
                    "restaurantId": rc.restaurant_id,
                    "menuItems": [
                        {
                            "menuItemId": item.menu_item_id,
                            "foodName": item.food_name,
                            "quantity": item.quantity
                        }
                        for item in rc.menu_items
                    ]
                }
                for rc in self.cart
            ],
            "totalPrice": total_price,
            "paymentMethod": self.payment_method
        }





