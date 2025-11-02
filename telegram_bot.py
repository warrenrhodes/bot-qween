import logging

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from actions.intent_handler import IntentHandler
from actions.nlp_processor import NLPProcessor
from config.config import Config
from database.database import Database
from session.session_manager import SessionManager

logger = logging.getLogger(__name__)


class TelegramBot:
    def __init__(
        self,
        database: Database,
        session_manager: SessionManager,
        nlp_processor: NLPProcessor,
        intent_handler: IntentHandler,
    ):
        self.db = database
        self.session_manager = session_manager
        self.nlp = nlp_processor
        self.intent_handler = intent_handler
        logger.info("TelegramBot initialized")

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = str(update.effective_user.id)
        logger.info(f"Start command from: {user_id}")

        session = self.session_manager.get_session(user_id)
        session.state = "BROWSING"

        response = self.intent_handler.handle("greeting", {}, session, "/start")
        await update.message.reply_text(response)

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = str(update.effective_user.id)
        logger.info(f"Help command from: {user_id}")

        help_text = """
            🤖 **Food Ordering Bot Help**

            I can help you:
            • Browse restaurants and menus
            • Search dishes (vegetarian, price range, etc.) 
            • Manage your cart
            • Complete orders with payment

            Try:
            - "Show me vegetarian options"
            - "Pizza under 5000 XAF"
            - "Add Gambas to cart"
            - "View cart"
            - "Checkout"

            Commands:
            /start - Start
            /cart - View cart
            /cancel - Cancel order
            /help - This help
        """
        await update.message.reply_text(help_text)

    async def cart_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = str(update.effective_user.id)
        logger.info(f"Cart command from: {user_id}")

        session = self.session_manager.get_session(user_id)
        response = self.intent_handler.handle("view_cart", {}, session, "/cart")
        await update.message.reply_text(response)

    async def cancel_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = str(update.effective_user.id)
        logger.info(f"Cancel from: {user_id}")

        self.session_manager.clear_session(user_id)
        await update.message.reply_text(
            "❌ Order cancelled and cart cleared. /start to begin again."
        )

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = str(update.effective_user.id)
        message = update.message.text

        logger.info(f"Message from {user_id}: {message}")

        session = self.session_manager.get_session(user_id)

        # Checkout flow
        if session.state in [
            "AWAITING_NAME",
            "AWAITING_PHONE",
            "AWAITING_ADDRESS",
            "AWAITING_PAYMENT_METHOD",
            "AWAITING_PAYMENT_NUMBER",
            "CONFIRMING_ORDER",
        ]:
            response = self.intent_handler.handle("checkout", {}, session, message)
            logger.info(f"Ai response: {response}")

            await update.message.reply_text(response)
            return

        # NLP processing
        try:
            classification = self.nlp.process_message(message, session.context)
            logger.info(
                f"Intent: {classification.intent} ({classification.confidence})"
            )

            response = self.intent_handler.handle(
                classification.intent, classification.entities, session, message
            )
            logger.info(f"Ai response: {response}")
            await update.message.reply_text(response)

        except Exception as e:
            logger.error(f"Error handling message: {e}", exc_info=True)
            await update.message.reply_text(
                "Sorry, I had trouble understanding. Try rephrasing?"
            )

    def run(self):
        logger.info("Starting Telegram bot...")

        app = Application.builder().token(Config.TELEGRAM_BOT_TOKEN).build()

        app.add_handler(CommandHandler("start", self.start_command))
        app.add_handler(CommandHandler("help", self.help_command))
        app.add_handler(CommandHandler("cart", self.cart_command))
        app.add_handler(CommandHandler("cancel", self.cancel_command))
        app.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message)
        )

        logger.info("Bot running...")
        app.run_polling(allowed_updates=Update.ALL_TYPES)
