# trade_parser.py

import re
import logging
from typing import List, Dict
from datetime import datetime
from occ_symbol_builder import build_occ_symbol

# Logging setup - skip file logging on iPad
try:
    import ui  # iPad detection
    IS_IPAD = True
except ImportError:
    IS_IPAD = False

if IS_IPAD:
    # On iPad, skip file logging due to sandboxing
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
else:
    logging.basicConfig(filename="skipped_trades.log", level=logging.WARNING, format="%(message)s")

def normalize_ticker(ticker: str) -> str:
    """Normalize ticker symbols for API compatibility."""
    ticker = ticker.strip().upper()
    # Handle BRK/B -> BRK.B conversion
    if ticker == "BRK/B":
        return "BRK.B"
    return ticker

def parse_trade_line(line: str, index: int) -> Dict[str, str]:
    """
    Parses a single trade line into a dictionary.
    
    Args:
        line (str): Trade line (e.g., "Sell AVGO $285.00 Put Expiring Sep 26, 2025").
        index (int): Line index for logging.
    
    Returns:
        Dict[str, str]: Parsed trade dictionary or None if invalid.
    """
    pattern = re.compile(r"Sell\s+([A-Z./]+)\s+\$([\d.]+)\s+(Put|PUT)\s+Expiring\s+([A-Za-z]+\s+\d{1,2},\s+\d{4})", re.IGNORECASE)
    match = pattern.match(line.strip())
    if not match:
        logging.warning(f"Skipping line #{index+1}: Invalid format: {line}")
        return None
    
    ticker, strike, option_type, expiration = match.groups()
    original_ticker = ticker  # Store original ticker from email
    ticker = normalize_ticker(ticker)
    try:
        strike = float(strike)
        exp_date = datetime.strptime(expiration, "%b %d, %Y")
        expiration_formatted = exp_date.strftime("%m/%d/%Y")
        expiration_for_occ = exp_date.strftime("%Y-%m-%d")
        symbol = build_occ_symbol(ticker, expiration_for_occ, strike, "P")  # Use normalized ticker
    except ValueError as e:
        logging.warning(f"Skipping line #{index+1}: Invalid strike or expiration: {e}\nLine: {line}")
        return None
    
    trade = {
        "action": "Sell to Open",
        "ticker": ticker,
        "original_ticker": original_ticker,  # Original ticker from email
        "strike": strike,
        "type": "P",
        "expiration": expiration_formatted,
        "quantity": 1,
        "ask_price": 0.01,
        "underlying": ticker,  # Use normalized ticker
        "symbol": symbol
    }
    logging.info(f"Parsed trade from line #{index+1}: {trade}")
    return trade

def parse_trade_lines(lines: List[str]) -> List[Dict[str, str]]:
    """
    Parses multiple trade lines into a list of trade dictionaries.
    
    Args:
        lines (List[str]): List of trade line strings.
    
    Returns:
        List[Dict[str, str]]: List of parsed trade dictionaries.
    """
    trades = []
    seen_trades = set()
    for index, line in enumerate(lines):
        trade = parse_trade_line(line, index)
        if not trade:
            continue
        trade_key = f"{trade['ticker']}_{trade['strike']}_{trade['expiration']}"
        if trade_key in seen_trades:
            logging.warning(f"Skipping duplicate trade: {trade_key}")
            continue
        seen_trades.add(trade_key)
        trades.append(trade)
    logging.info(f"Parsed {len(trades)} unique trade(s)")
    return trades