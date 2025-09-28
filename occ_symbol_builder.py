# occ_symbol_builder.py

from datetime import datetime
import logging

logger = logging.getLogger(__name__)

def build_occ_symbol(ticker: str, expiration: str, strike: float, call_put: str) -> str:
    if call_put not in ("C", "P"):
        raise ValueError(f"[OCC] Invalid call_put value: {call_put}. Must be 'C' or 'P'")
    if not ticker or len(ticker.strip()) == 0:
        raise ValueError(f"[OCC] Invalid ticker: {ticker}")
    # Normalize ticker for OCC format
    ticker_clean = ticker.strip().upper()
    if "." in ticker_clean:
        ticker_clean = ticker_clean.replace(".", "")
    exp_date = datetime.strptime(expiration, "%Y-%m-%d")
    exp_formatted = exp_date.strftime("%y%m%d")
    strike_int = int(strike * 1000)
    # Pad ticker to exactly 6 characters with spaces for OCC format
    ticker_padded = ticker_clean.ljust(6)
    strike_padded = f"{strike_int:08d}"
    symbol = f"{ticker_padded}{exp_formatted}{call_put}{strike_padded}"
    logger.debug(f"Built OCC symbol: {symbol}")
    return symbol