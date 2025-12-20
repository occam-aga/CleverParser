"""
Configuration module for LiveJournal AI Research App.
"""

import os
import sys
from datetime import datetime

from dotenv import load_dotenv


class Config:
    """Application configuration loaded from environment variables."""

    def __init__(self):
        load_dotenv()

        # Required credentials
        self.username = self._get_required('LJ_USERNAME')
        self.password = self._get_required('LJ_PASSWORD')
        self.usejournal = self._get_required('LJ_USEJOURNAL')

        # API settings
        self.server_url = os.getenv('LJ_SERVER_URL', 'https://www.livejournal.com/interface/xmlrpc')
        self.user_agent_email = os.getenv('LJ_USER_AGENT_EMAIL', 'bot@example.com')

        # Processing settings
        self.start_date = self._parse_date(os.getenv('LJ_START_DATE', '2024-01-01'))
        self.batch_size = int(os.getenv('LJ_BATCH_SIZE', '50'))
        self.max_comment_level = int(os.getenv('LJ_MAX_COMMENT_LEVEL', '3'))
        self.request_delay = float(os.getenv('LJ_REQUEST_DELAY', '1.0'))

        # Output settings
        self.max_posts = int(os.getenv('LJ_MAX_POSTS', '0'))  # 0 = unlimited

        # OpenAI settings
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        self.azure_endpoint = os.getenv('AZURE_OPENAI_ENDPOINT')

    def _get_required(self, key: str) -> str:
        """Get a required environment variable or exit with error."""
        value = os.getenv(key)
        if not value:
            print(f"Error: Required environment variable {key} is not set.")
            print("Please check your .env file.")
            sys.exit(1)
        return value

    def _parse_date(self, date_str: str) -> datetime:
        """Parse date string in YYYY-MM-DD format."""
        try:
            return datetime.strptime(date_str, '%Y-%m-%d')
        except ValueError:
            print(f"Error: Invalid date format '{date_str}'. Use YYYY-MM-DD.")
            sys.exit(1)
