# utils.py

import logging
import os
from datetime import datetime

# Try to import dotenv, but make it optional for iPad
try:
    from dotenv import load_dotenv
    DOTENV_AVAILABLE = True
except ImportError:
    DOTENV_AVAILABLE = False
    # Create a dummy load_dotenv function for iPad
    def load_dotenv(file=None):
        if file and os.path.exists(file):
            # Manually load env file on iPad
            with open(file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        key, value = line.split('=', 1)
                        os.environ[key.strip()] = value.strip()
        return True

logger = logging.getLogger(__name__)

def validate_trade_schema(trade: dict, raise_on_error: bool = False) -> list:
    """Validates the trade schema."""
    REQUIRED_KEYS = ["ticker", "expiration", "strike", "symbol", "type", "action", "quantity", "ask_price", "underlying"]
    missing = [k for k in REQUIRED_KEYS if k not in trade]
    if trade.get("type") not in ["P", "Put"]:
        missing.append("invalid_type")
    if trade.get("action") != "Sell to Open":
        missing.append("invalid_action")
    if trade.get("quantity", 0) <= 0:
        missing.append("invalid_quantity")
    if missing and raise_on_error:
        raise ValueError(f"Missing or invalid fields: {missing}")
    return missing

def load_config() -> dict:
    """Loads configuration from .env file."""
    load_dotenv()
    config = {
        "TT_ACCOUNT": os.getenv("TT_ACCOUNT"),
        "TT_REFRESH_TOKEN": os.getenv("TT_REFRESH_TOKEN"),
        "TT_CLIENT_ID": os.getenv("TT_CLIENT_ID"),
        "TT_CLIENT_SECRET": os.getenv("TT_CLIENT_SECRET"),
        "EMAIL_ADDRESS": os.getenv("EMAIL_ADDRESS"),
        "EMAIL_PASSWORD": os.getenv("EMAIL_PASSWORD"),
        "IMAP_HOST": os.getenv("IMAP_HOST"),
        "SUBJECT_FILTER": os.getenv("SUBJECT_FILTER"),
        "STAGING_MODE": os.getenv("STAGING_MODE", "False").lower() == "true",
        "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO")
    }
    missing = [k for k, v in config.items() if v is None]
    if missing:
        logger.error(f"Missing config values: {missing}")
        raise ValueError(f"Missing config values: {missing}")
    return config

def get_date_from_string(date_str: str) -> str:
    """Parses email date string to YYYY-MM-DD HH:MM:SS format."""
    try:
        parsed_date = datetime.strptime(date_str, "%a, %d %b %Y %H:%M:%S %z")
        return parsed_date.strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e:
        logger.warning(f"Failed to parse date '{date_str}': {str(e)}")
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")