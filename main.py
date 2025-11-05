import argparse
from threading import Thread

from actions.cart_service import CartService
from actions.intent_handler import IntentHandler
from actions.nlp_processor import NLPProcessor
from actions.order_service import OrderService
from actions.response_generator import ResponseGenerator
from config.config import config
from config.logger import get_logger, setup_logging
from database.database import Database
from session.session_manager import SessionManager
from telegram_bot import TelegramBot
from utils.disambiguation import initialize_disambiguation

setup_logging()
logger = get_logger(__name__)


def main():
    """Main application entry point"""

    # Print configuration
    config.print_config()
    parser = argparse.ArgumentParser(description="Food Ordering Chatbot")
    parser.add_argument(
        "--platform",
        choices=["telegram", "whatsapp", "both"],
        default="telegram",
        help="Platform to run the bot on",
    )

    args = parser.parse_args()

    logger.info("=" * 80)
    logger.info("Starting Food Ordering Chatbot")
    logger.info("=" * 80)

    # Initialize components
    logger.info("Initializing components...")

    database = Database()
    session_manager = SessionManager()
    nlp_processor = NLPProcessor()
    response_generator = ResponseGenerator()
    cart_service = CartService(database)
    order_service = OrderService(cart_service)
    intent_handler = IntentHandler(
        database, cart_service, order_service, response_generator
    )

    initialize_disambiguation(database)
    logger.info("✅ Disambiguation system initialized")

    logger.info("✅ User preferences manager initialized")

    logger.info("All components initialized successfully")

    # Run bot(s)
    if args.platform == "telegram":
        telegram_bot = TelegramBot(
            database, session_manager, nlp_processor, intent_handler
        )
        telegram_bot.run()

    # elif args.platform == 'whatsapp':
    #     whatsapp_bot = WhatsAppBot(database, session_manager, nlp_processor, intent_handler)
    #     whatsapp_bot.run()

    elif args.platform == "both":
        # Run both in separate threads

        telegram_bot = TelegramBot(
            database, session_manager, nlp_processor, intent_handler
        )
        # whatsapp_bot = WhatsAppBot(database, session_manager, nlp_processor, intent_handler)

        telegram_thread = Thread(target=telegram_bot.run)
        # whatsapp_thread = Thread(target=whatsapp_bot.run)

        telegram_thread.start()
        # whatsapp_thread.start()

        telegram_thread.join()
        # whatsapp_thread.join()


if __name__ == "__main__":
    main()
