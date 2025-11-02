"""
Logging configuration for the Spreeloop Telegram Bot.
Sets up structured logging with different levels and formats.
"""

import logging
import sys
from pythonjsonlogger import jsonlogger
from config.config import config


def setup_logging():
    """
    Configure logging for the application.
    Sets up both console and file logging with appropriate formats.
    """
    
    # Get log level from config
    log_level = getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)
    
    # Create logger
    logger = logging.getLogger()
    logger.setLevel(log_level)
    
    # Remove existing handlers
    logger.handlers = []
    
    # Console Handler (human-readable format)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    
    console_format = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    
    # File Handler (JSON format for production)
    if config.ENABLE_LOGGING:
        try:
            file_handler = logging.FileHandler('bot.log')
            file_handler.setLevel(log_level)
            
            json_format = jsonlogger.JsonFormatter(
                '%(asctime)s %(name)s %(levelname)s %(message)s'
            )
            file_handler.setFormatter(json_format)
            
            logger.addHandler(file_handler)
        except Exception as e:
            print(f"Warning: Could not create log file: {e}")
    
    logger.addHandler(console_handler)
    
    # Set specific log levels for noisy libraries
    logging.getLogger('telegram').setLevel(logging.WARNING)
    logging.getLogger('firebase_admin').setLevel(logging.WARNING)
    logging.getLogger('google.cloud').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    
    logger.info("✅ Logging configured successfully")


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the given name.
    
    Args:
        name: Logger name (usually __name__ of the module)
        
    Returns:
        Logger instance
    """
    return logging.getLogger(name)