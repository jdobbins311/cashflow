# trade_runner.py

import logging
from datetime import datetime
import json
import os
from typing import Dict, List
from token_manager import TokenManager

logger = logging.getLogger(__name__)

def map_symbol_for_tastytrade(trade: dict) -> dict:
    """Maps symbols for Tastytrade API compatibility."""
    # Tastytrade uses BRK.B format, not BRK/B
    # No mapping needed - BRK.B is correct
    return trade

def format_expiration_for_tastytrade(expiration: str) -> str:
    """Formats expiration to "yymmdd"."""
    return datetime.strptime(expiration, "%m/%d/%Y").strftime("%y%m%d")

def format_strike_for_tastytrade(strike: float) -> str:
    """Formats strike to 8-digit string."""
    return f"{int(strike * 1000):08d}"

def validate_symbol(token_manager: TokenManager, symbol: str) -> bool:
    """Validates symbol exists by attempting to fetch a quote."""
    try:
        # Try to fetch a quote for the symbol
        quote = token_manager.fetch_option_quote(symbol, None, None)
        if quote and quote.get("ask_price") is not None and quote.get("ask_price") > 0:
            return True
        else:
            return False
    except Exception as e:
        return False

def enrich_trade(trade: dict) -> dict:
    """Sets defaults for quantity, prices, equity price."""
    trade.setdefault("quantity", 1)
    trade.setdefault("ask_price", 5.0)
    trade.setdefault("equity_price", 100.0)
    return trade

def validate_and_place_trades(trades: list, config: dict) -> list:
    """Validates, calculates margins/quantities, places orders."""
    logger.info(f"Config received in validate_and_place_trades: {config}")
    logger.info(f"STAGING_MODE in config: {config.get('STAGING_MODE')}")
    
    token_manager = TokenManager(
        override_refresh_token=config["TT_REFRESH_TOKEN"],
        override_client_id=config["TT_CLIENT_ID"],
        override_client_secret=config["TT_CLIENT_SECRET"]
    )
    
    placements = []
    for trade in trades:
        # Enrich and map symbols
        trade = enrich_trade(trade)
        trade = map_symbol_for_tastytrade(trade)
        
        # Validate symbol and fetch real market price (skip validation in staging mode)
        staging_mode = config.get("STAGING_MODE", False)
        logger.info(f"STAGING_MODE from config: {staging_mode} (type: {type(staging_mode)})")
        
        if not staging_mode:
            # Fetch real market data for the option
            try:
                logger.info(f"Fetching real market data for {trade['symbol']}")
                quote = token_manager.fetch_option_quote(trade["symbol"], None, None)
                logger.info(f"Quote result: {quote}")
                if quote and quote.get("ask_price") is not None and quote.get("ask_price") > 0:
                    old_price = trade.get("ask_price", "not set")
                    trade["ask_price"] = float(quote["ask_price"])
                    logger.info(f"Updated ask_price from {old_price} to real market price: ${trade['ask_price']}")
                else:
                    logger.error(f"Could not fetch valid ask price from market for {trade['symbol']}: {quote}")
                    placements.append({"status": "error", "message": "Could not fetch valid ask price from market", "symbol": trade["symbol"]})
                    continue
            except Exception as e:
                logger.error(f"Market data fetch failed for {trade['symbol']}: {str(e)}")
                placements.append({"status": "error", "message": f"Market data fetch failed: {str(e)}", "symbol": trade["symbol"]})
                continue
        else:
            logger.info(f"Staging mode enabled, skipping market data fetch for {trade['symbol']}")
            
        # Calculate max contracts
        try:
            max_contracts = token_manager.calculate_max_contracts(trade, config["TT_ACCOUNT"], config.get("STAGING_MODE", False), config.get("FIXED_MARGIN_CEILING", 6000.00), config.get("MAX_CONTRACTS", 15))
            trade["quantity"] = max_contracts
        except Exception as e:
            placements.append({"status": "error", "message": f"Margin calculation failed: {str(e)}", "symbol": trade["symbol"]})
            continue
        
        # Place order
        try:
            order_id = token_manager.place_order(config["TT_ACCOUNT"], trade, config.get("STAGING_MODE", False))
            placements.append({"status": "success", "order_id": order_id, "symbol": trade["symbol"]})
        except Exception as e:
            placements.append({"status": "error", "message": str(e), "symbol": trade["symbol"]})
    
    return placements