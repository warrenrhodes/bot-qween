from config.logger import get_logger
from database.database import Database
from database.models import CartItem, RestaurantCart, UserSession

logger = get_logger(__name__)


class CartService:
    """Cart management service"""

    def __init__(self, database: Database):
        self.db = database
        logger.info("CartService initialized")

    def add_to_cart(
        self, session: UserSession, restaurant_id: str, item_id: str, quantity: int = 1
    ) -> bool:
        """Add item to cart"""
        logger.info(
            f"Adding to cart: restaurant={restaurant_id}, item={item_id}, qty={quantity}"
        )

        restaurant = self.db.get_restaurant(restaurant_id)
        if not restaurant:
            logger.warning(f"Restaurant not found: {restaurant_id}")
            return False

        item = restaurant["menuItems"].get(item_id)
        if not item or not item.get("isAvailable"):
            logger.warning(f"Item not available: {item_id}")
            return False

        # Find or create restaurant cart
        rest_cart = next(
            (rc for rc in session.cart if rc.restaurant_id == restaurant_id), None
        )
        if not rest_cart:
            rest_cart = RestaurantCart(
                restaurant_id=restaurant_id, restaurant_name=restaurant["brandName"]
            )
            session.cart.append(rest_cart)

        # Add or update item
        cart_item = next(
            (ci for ci in rest_cart.menu_items if ci.menu_item_id == item_id), None
        )
        if cart_item:
            cart_item.quantity += quantity
        else:
            rest_cart.menu_items.append(
                CartItem(
                    menu_item_id=item_id, food_name=item["foodName"], quantity=quantity
                )
            )

        logger.info(f"Item added successfully. Cart size: {len(session.cart)}")
        return True

    def remove_from_cart(
        self, session: UserSession, restaurant_id: str, item_id: str
    ) -> bool:
        """Remove item from cart"""
        logger.info(f"Removing from cart: restaurant={restaurant_id}, item={item_id}")

        for rest_cart in session.cart:
            if rest_cart.restaurant_id == restaurant_id:
                rest_cart.menu_items = [
                    item
                    for item in rest_cart.menu_items
                    if item.menu_item_id != item_id
                ]
                if not rest_cart.menu_items:
                    session.cart.remove(rest_cart)
                logger.info("Item removed successfully")
                return True

        logger.warning("Item not found in cart")
        return False

    def get_cart_total(self, session: UserSession) -> float:
        """Calculate cart total"""
        logger.debug("Calculating cart total")
        total = 0.0

        for rest_cart in session.cart:
            restaurant = self.db.get_restaurant(rest_cart.restaurant_id)
            if restaurant:
                for cart_item in rest_cart.menu_items:
                    item = restaurant["menuItems"].get(cart_item.menu_item_id)
                    if item:
                        item_price = item["priceInXAF"] + item.get("packageFee", 0)
                        total += item_price * cart_item.quantity

        logger.debug(f"Cart total: {total} XAF")
        return total

    def clear_cart(self, session: UserSession):
        """Clear cart"""
        logger.info("Clearing cart")
        session.cart.clear()
