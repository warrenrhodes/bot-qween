from typing import Dict

from database.models import UserSession
import logging

logger = logging.getLogger(__name__)



class SessionManager:
    def __init__(self):
        self.sessions: Dict[str, UserSession] = {}
        logger.info("SessionManager initialized")
    
    def get_session(self, user_id: str) -> UserSession:
        if user_id not in self.sessions:
            logger.info(f"Creating new session for user: {user_id}")
            self.sessions[user_id] = UserSession(user_id=user_id)
        return self.sessions[user_id]
    
    def clear_session(self, user_id: str):
        logger.info(f"Clearing session for user: {user_id}")
        if user_id in self.sessions:
            del self.sessions[user_id]