from typing import Dict

from config.logger import get_logger
from database.models import UserSession

logger = get_logger(__name__)


class SessionManager:
    """Enhanced session manager with context tracking"""

    def __init__(self):
        self.sessions: Dict[str, UserSession] = {}
        logger.info("SessionManager initialized")

    def get_session(self, user_id: str) -> UserSession:
        """Get or create user session"""
        if user_id not in self.sessions:
            logger.info(f"Creating new session for user: {user_id}")
            self.sessions[user_id] = UserSession(user_id=user_id)
        return self.sessions[user_id]

    def clear_session(self, user_id: str):
        """Clear user session"""
        logger.info(f"Clearing session for user: {user_id}")
        if user_id in self.sessions:
            del self.sessions[user_id]

    def update_context(self, user_id: str, key: str, value: any):
        """Update session context"""
        session = self.get_session(user_id)
        session.context[key] = value
        logger.debug(f"Updated context for {user_id}: {key}={value}")

    def get_context(self, user_id: str) -> Dict:
        """Get session context"""
        session = self.get_session(user_id)
        return session.context
