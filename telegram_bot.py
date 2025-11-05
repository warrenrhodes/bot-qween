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
from config.logger import get_logger
from database.database import Database
from session.session_manager import SessionManager
from utils.conversation_logger import conversation_logger
from utils.conversation_manager import conversation_manager

logger = get_logger(__name__)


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
            ðŸ¤– **Food Ordering Bot Help**

            I can help you:
            â€¢ Browse restaurants and menus
            â€¢ Search dishes (vegetarian, price range, etc.) 
            â€¢ Manage your cart
            â€¢ Complete orders with payment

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
        response = self.intent_handler.handle(
            Config.ITENT_VARIATIONS.VIEW_CART.value, {}, session, "/cart"
        )
        await update.message.reply_text(response)

    async def cancel_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = str(update.effective_user.id)
        logger.info(f"Cancel from: {user_id}")

        self.session_manager.clear_session(user_id)
        await update.message.reply_text(
            "âŒ Order cancelled and cart cleared. /start to begin again."
        )

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = str(update.effective_user.id)
        message = update.message.text

        logger.info(f"Message from {user_id}: {message}")

        session = self.session_manager.get_session(user_id)

        # Get conversation context
        conv_context = conversation_manager.get_context(user_id)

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
            logger.info(f"Checkout response: {response[:100]}...")

            # Log the interaction
            conversation_logger.log_interaction(
                user_id=user_id,
                message=message,
                intent="checkout",
                entities={},
                confidence=1.0,
                response=response,
                session_state=session.state,
                cart_items=len(session.cart),
            )

            # Add to conversation history
            conversation_manager.add_turn(
                user_id=user_id,
                user_message=message,
                intent="checkout",
                entities={},
                bot_response=response,
                confidence=1.0,
                session_state=session.state,
            )

            await update.message.reply_text(response)
            return

        # NLP processing
        try:
            # Process with conversation context
            intent, confidence, entities = self.nlp.process_message(
                message, conv_context
            )

            logger.info(f"Intent: {intent} ({confidence:.2f})")

            # Handle the intent
            response = self.intent_handler.handle(intent, entities, session, message)
            logger.info(f"Bot response: {response[:100]}...")

            # Log the interaction
            conversation_logger.log_interaction(
                user_id=user_id,
                message=message,
                intent=intent,
                entities=entities,
                confidence=confidence,
                response=response,
                session_state=session.state,
                cart_items=len(session.cart),
                metadata={
                    "conversation_turns": len(
                        conversation_manager.get_or_create_conversation(user_id).turns
                    )
                },
            )

            # Add to conversation history
            conversation_manager.add_turn(
                user_id=user_id,
                user_message=message,
                intent=intent,
                entities=entities,
                bot_response=response,
                confidence=confidence,
                session_state=session.state,
            )

            await update.message.reply_text(response)

        except Exception as e:
            logger.error(f"Error handling message: {e}", exc_info=True)

            # Log the error
            conversation_logger.log_error(
                user_id=user_id,
                message=message,
                error=str(e),
                context={"session_state": session.state},
            )

            await update.message.reply_text(
                "Sorry, I had trouble understanding. Try rephrasing?"
            )

    async def favorites_command(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ):
        """Show user's favorite items"""
        user_id = str(update.effective_user.id)
        logger.info(f"Favorites command from: {user_id}")

        await update.message.reply_text(
            "⭐ You don't have any favorites yet!\n\nAdd items by saying 'add [item] to favorites'"
        )

    async def orders_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show user's order history"""
        user_id = str(update.effective_user.id)
        logger.info(f"Orders command from: {user_id}")

        await update.message.reply_text(
            "📦 You haven't placed any orders yet!\n\nBrowse our menu and place your first order!"
        )

    async def settings_command(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ):
        """Show user settings"""
        user_id = str(update.effective_user.id)
        logger.info(f"Settings command from: {user_id}")

        response = "⚙️ **Your Settings:**\n\n"

        response += "\n**Commands:**\n"
        response += "• `/language en` or `/language fr` - Change language\n"
        response += "• Say 'save this address' during checkout\n"
        response += "• Say 'set payment to MTN' to set default"

        await update.message.reply_text(response)

    def run(self):
        logger.info("Starting Telegram bot...")

        app = Application.builder().token(Config.TELEGRAM_BOT_TOKEN).build()

        app.add_handler(CommandHandler("start", self.start_command))
        app.add_handler(CommandHandler("help", self.help_command))
        app.add_handler(CommandHandler("cart", self.cart_command))
        app.add_handler(CommandHandler("cancel", self.cancel_command))
        app.add_handler(CommandHandler("favorites", self.favorites_command))
        app.add_handler(CommandHandler("orders", self.orders_command))
        app.add_handler(CommandHandler("settings", self.settings_command))
        app.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message)
        )

        logger.info("Bot running...")
        app.run_polling(allowed_updates=Update.ALL_TYPES)
