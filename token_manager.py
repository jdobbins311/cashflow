# token_manager.py

import json
import logging
import os
from datetime import datetime, timedelta
from urllib.parse import quote
import time

# Try to import httpx, fallback to requests, then urllib for iPad compatibility
try:
    import httpx
    HTTPX_AVAILABLE = True
    HTTP_LIBRARY = "httpx"
except ImportError:
    try:
        import requests
        HTTPX_AVAILABLE = False
        HTTP_LIBRARY = "requests"
        # Create httpx-like interface using requests
        class httpx:
            class Client:
                def __init__(self, **kwargs):
                    pass
                def post(self, url, **kwargs):
                    return requests.post(url, **kwargs)
                def get(self, url, **kwargs):
                    return requests.get(url, **kwargs)
                def __enter__(self):
                    return self
                def __exit__(self, *args):
                    pass
        print("Using requests as fallback for httpx")
    except ImportError:
        try:
            import urllib.request
            import urllib.parse
            import json as json_lib
            HTTPX_AVAILABLE = False
            HTTP_LIBRARY = "urllib"
            # Create httpx-like interface using urllib
            class httpx:
                class Client:
                    def __init__(self, **kwargs):
                        pass
                    def post(self, url, data=None, headers=None, **kwargs):
                        if data and isinstance(data, dict):
                            data = urllib.parse.urlencode(data).encode('utf-8')
                        req = urllib.request.Request(url, data=data, headers=headers or {})
                        try:
                            with urllib.request.urlopen(req) as response:
                                return UrllibResponse(response)
                        except Exception as e:
                            return UrllibResponse(error=e)
                    def get(self, url, headers=None, **kwargs):
                        req = urllib.request.Request(url, headers=headers or {})
                        try:
                            with urllib.request.urlopen(req) as response:
                                return UrllibResponse(response)
                        except Exception as e:
                            return UrllibResponse(error=e)
                    def __enter__(self):
                        return self
                    def __exit__(self, *args):
                        pass

            class UrllibResponse:
                def __init__(self, response=None, error=None):
                    self.response = response
                    self.error = error
                    if response:
                        self.status_code = 200
                        self.text = response.read().decode('utf-8')
                        try:
                            self.json = lambda: json_lib.loads(self.text)
                        except:
                            self.json = lambda: None
                    else:
                        self.status_code = 500
                        self.text = str(error)
                        self.json = lambda: None

            print("Using urllib as fallback for httpx/requests")
        except ImportError:
            raise ImportError("Neither httpx, requests, nor urllib available. This should not happen.")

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

# Set up logging
logging.basicConfig(level=os.getenv("LOG_LEVEL", "DEBUG"), format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)
logger.propagate = True

class TokenManager:
    def __init__(self, override_refresh_token=None, override_client_id=None, override_client_secret=None):
        load_dotenv()
        self.client_id = override_client_id or os.getenv("TT_CLIENT_ID")
        if not self.client_id:
            raise ValueError("TT_CLIENT_ID is not set in environment or override")
        self.refresh_token = override_refresh_token or os.getenv("TT_REFRESH_TOKEN")
        if not self.refresh_token:
            raise ValueError("TT_REFRESH_TOKEN is not set in environment or override")
        self.client_secret = override_client_secret or os.getenv("TT_CLIENT_SECRET")
        if not self.client_secret:
            logger.warning("TT_CLIENT_SECRET is not set in environment or override; token refresh may fail")
        self.api_host = "https://api.tastytrade.com"
        self.user_agent = os.getenv("TT_USER_AGENT", "CCF Trading System")
        self.token_file = ".token.json"
        self.access_token = self._load_token()

    def _load_token(self):
        if os.path.exists(self.token_file):
            try:
                with open(self.token_file, 'r') as f:
                    data = json.load(f)
                    if data.get("expires_at", 0) > self._get_current_timestamp():
                        return data.get("access_token")
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Failed to load token from {self.token_file}: {str(e)}")
        return None

    def _save_token(self, token_data):
        try:
            with open(self.token_file, 'w') as f:
                json.dump(token_data, f)
            logger.debug("Token refreshed and saved to .token.json")
        except IOError as e:
            logger.error(f"Failed to save token to {self.token_file}: {str(e)}")

    def _get_current_timestamp(self):
        return int(datetime.utcnow().timestamp())

    def _normalize_symbol(self, symbol):
        """Normalize option symbol to ensure exactly 6-character ticker field, right-padded with spaces."""
        parts = symbol.strip().split(" ", 1)
        if len(parts) != 2:
            logger.warning(f"Invalid symbol format: {symbol}. Expected 'TICKER OPTION_CODE'")
            return symbol
        ticker, option_code = parts
        # Normalize ticker (handle BRK/B -> BRK.B)
        ticker = self._normalize_ticker(ticker)
        # Remove leading spaces from option_code
        option_code = option_code.lstrip()
        # Ensure ticker is exactly 6 characters, right-padded with spaces
        ticker = ticker[:6].ljust(6)
        normalized = f"{ticker}{option_code}"
        if normalized != symbol:
            logger.debug(f"Normalized symbol: {symbol} -> {normalized}")
        return normalized

    def _normalize_ticker(self, ticker):
        """Normalize ticker symbols for Tastytrade API compatibility."""
        ticker = ticker.strip().upper()
        # Handle BRK/B -> BRK.B conversion
        if ticker == "BRK/B":
            return "BRK.B"
        # For option symbols, remove dots from tickers
        if "." in ticker:
            ticker = ticker.replace(".", "")
        return ticker
        return ticker

    def get_access_token(self, retries=2, delay=1):
        if self.access_token:
            logger.debug("Using cached access token")
            return self.access_token
        
        logger.info("No cached token, refreshing access token")
        payload = {
            "client_id": self.client_id,
            "refresh_token": self.refresh_token,
            "grant_type": "refresh_token"
        }
        if self.client_secret:
            payload["client_secret"] = self.client_secret
        logger.debug(f"OAuth payload: client_id={self.client_id[:10]}..., refresh_token_length={len(self.refresh_token)}")
        headers = {
            "User-Agent": self.user_agent,
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        url = f"{self.api_host}/oauth/token"

        for attempt in range(retries + 1):
            try:
                logger.debug(f"Attempting token refresh (attempt {attempt + 1}/{retries + 1})")
                response = httpx.post(url, json=payload, headers=headers, timeout=5)
                logger.info(f"Token refresh HTTP response: {response.status_code} {response.reason_phrase}")
                logger.debug(f"Token refresh response body: {response.text}")
                if response.status_code == 200:
                    token_data = response.json()
                    if "access_token" in token_data:
                        expires_in = token_data.get("expires_in", 3600)
                        token_data["expires_at"] = self._get_current_timestamp() + expires_in
                        self._save_token(token_data)
                        self.access_token = token_data["access_token"]
                        logger.info("Token refresh successful")
                        return self.access_token
                    else:
                        logger.error(f"No access_token in response: {response.text}")
                        raise ValueError("No access_token in response")
                else:
                    logger.error(f"Token refresh failed: {response.status_code} {response.text}")
                    raise ValueError(f"Token refresh failed: {response.status_code}")
            except httpx.RequestError as e:
                logger.error(f"Network error on token refresh (attempt {attempt + 1}/{retries + 1}): {str(e)}")
                if attempt == retries:
                    raise
                time.sleep(delay)
        raise ValueError("Failed to refresh token after retries")

    def fetch_option_quote(self, symbol, strike, expiration):
        access_token = self.get_access_token()
        normalized_symbol = self._normalize_symbol(symbol)
        encoded_symbol = quote(normalized_symbol, safe='')
        urls = [
            f"{self.api_host}/market-data/by-type?equity-option={encoded_symbol}&fields=bid,ask,underlying_price&include-delayed=true",
            f"{self.api_host}/quotes?symbols={encoded_symbol}"
        ]
        headers = {
            "Authorization": f"Bearer {access_token}",
            "User-Agent": self.user_agent,
            "Accept": "application/json"
        }
        quote_result = {}
        for url in urls:
            for attempt in range(3):
                try:
                    response = httpx.get(url, headers=headers, timeout=5)
                    logger.debug(f"HTTP Request: GET {url} \"{response.status_code} {response.reason_phrase}\"")
                    
                    if response.status_code == 200:
                        try:
                            response_data = response.json()
                            logger.debug(f"Quote response for {symbol} from {url}: {response.status_code} {json.dumps(response_data, indent=2)}")
                        except json.JSONDecodeError as e:
                            logger.warning(f"Invalid JSON response for {symbol} from {url}: {e}")
                            continue
                        
                        if "data" in response_data and "items" in response_data["data"] and response_data["data"]["items"]:
                            item = response_data["data"]["items"][0]
                            ask_price = item.get("ask")
                            underlying_price = item.get("underlying_price")
                            try:
                                ask_price = float(ask_price) if ask_price is not None else None
                                underlying_price = float(underlying_price) if underlying_price is not None else None
                            except (ValueError, TypeError):
                                logger.warning(f"Invalid numeric format for ask_price {ask_price} or underlying_price {underlying_price} for {symbol} from {url}")
                                continue
                            if ask_price is not None and ask_price > 0:
                                quote_result = {"ask_price": ask_price, "equity_price": underlying_price}
                                logger.debug(f"Successfully fetched quote for {symbol}: ask={ask_price}, equity={underlying_price}")
                                return quote_result
                            else:
                                logger.warning(f"Invalid ask_price for {symbol}: {ask_price} from {url}")
                                continue
                        else:
                            logger.warning(f"No valid quote data for {symbol} from {url}: {json.dumps(response_data, indent=2)}")
                    elif response.status_code in (404, 429):
                        logger.warning(f"Quote fetch failed for {symbol} from {url}: {response.status_code} {response.reason_phrase}")
                        if response.status_code == 429:
                            time.sleep(2 ** attempt)
                            continue
                    else:
                        logger.error(f"Quote fetch failed for {symbol} from {url}: {response.status_code} {response.text}")
                    break
                except httpx.RequestError as e:
                    logger.error(f"Network error fetching quote for {symbol} from {url} (attempt {attempt + 1}/3): {str(e)}")
                    if attempt == 2:
                        break
                    time.sleep(2 ** attempt)
        if not quote_result:
            logger.warning(f"No valid quote data for {symbol} from any endpoint")
        return quote_result

    def calculate_max_contracts(self, trade, account_number, staging_mode=False, fixed_margin_ceiling=6000.00, max_contracts_limit=15):
        """
        Calculate the maximum number of contracts that can be traded based on account buying power
        and margin requirements from dry-run, respecting $6,000 limit and max contracts limit.
        
        Args:
            trade (dict): Trade dictionary with symbol, ask_price, and other details.
            account_number (str): Tastytrade account number.
            staging_mode (bool): If True, use $5.00 limit price for dry-run; otherwise, use ask_price.
            fixed_margin_ceiling (float): Maximum margin amount allowed per trade.
            max_contracts_limit (int): Maximum number of contracts allowed per trade.
        
        Returns:
            int: Maximum number of contracts allowed within all constraints.
        """
        if not account_number:
            logger.error("Invalid account number")
            raise ValueError("Invalid account number")
        
        try:
            # Fetch account buying power
            headers = {
                "Authorization": f"Bearer {self.get_access_token()}",
                "User-Agent": self.user_agent,
                "Accept": "application/json"
            }
            url = f"{self.api_host}/accounts/{account_number}/balances"
            for attempt in range(3):
                try:
                    response = httpx.get(url, headers=headers, timeout=5)
                    logger.debug(f"HTTP Request: GET {url} \"{response.status_code} {response.reason_phrase}\"")
                    response_data = response.json()
                    logger.debug(f"Account balances response: {json.dumps(response_data, indent=2)}")
                    
                    if response.status_code != 200:
                        logger.error(f"Failed to fetch account balances: {response.status_code} {response.text}")
                        raise ValueError("Failed to fetch account balances")
                    
                    buying_power = float(response_data.get("data", {}).get("derivative-buying-power", 0))
                    logger.debug(f"Account derivative buying power: ${buying_power}")
                    break
                except (httpx.RequestError, json.JSONDecodeError) as e:
                    logger.error(f"Network error fetching balances (attempt {attempt + 1}/3): {str(e)}")
                    if attempt == 2:
                        raise
                    time.sleep(2 ** attempt)
            
            # Normalize symbol and use ask price for dry-run margin calculation
            trade_for_dry_run = trade.copy()
            trade_for_dry_run["symbol"] = self._normalize_symbol(trade["symbol"])
            trade_for_dry_run["quantity"] = 1  # Use 1 contract for accurate per-contract margin
            # Use ask price for margin calculation, but this will be overridden in _validate_order_dry_run
            trade_for_dry_run["ask_price"] = trade.get("ask_price", 5.00)
            
            # Use dry-run to get accurate margin from Tastytrade
            try:
                margin_per_contract = self._validate_order_dry_run(trade_for_dry_run, account_number)
            except ValueError as e:
                logger.error(f"Dry-run failed for {trade['symbol']}: {str(e)}. Cannot calculate margin without Tastytrade data.")
                raise ValueError(f"Cannot calculate margin for {trade['symbol']}: {str(e)}")
                
            # Calculate max contracts respecting fixed margin ceiling limit, buying power, and max contracts limit
            max_contracts = max(1, min(int(buying_power / margin_per_contract), int(fixed_margin_ceiling / margin_per_contract), max_contracts_limit))
            logger.debug(f"Calculated max contracts for {trade['symbol']}: {max_contracts} (margin_per_contract: ${margin_per_contract:.2f}, ceiling: ${fixed_margin_ceiling:.2f}, max_limit: {max_contracts_limit})")
            return max_contracts
        except Exception as e:
            logger.error(f"Failed to calculate max contracts for {trade['symbol']}: {str(e)}")
            raise

    def _validate_order_dry_run(self, trade, account_number):
        payload = {
            "account-number": account_number,
            "order-type": "Limit",
            "price": str(trade.get("ask_price", 5.00)),
            "price-effect": "Credit" if trade["action"] == "Sell to Open" else "Debit",
            "time-in-force": "Day",
            "underlying-symbol": self._normalize_ticker(trade.get("underlying", "")),
            "underlying-instrument-type": "Equity Option",
            "legs": [
                {
                    "instrument-type": "Equity Option",
                    "symbol": self._normalize_symbol(trade.get("symbol", "")),
                    "quantity": int(trade.get("quantity", 1)),
                    "action": trade["action"]
                }
            ]
        }
        headers = {
            "Authorization": f"Bearer {self.get_access_token()}",
            "Content-Type": "application/json",
            "User-Agent": self.user_agent,
            "Accept": "application/json"
        }
        url = f"{self.api_host}/accounts/{account_number}/orders/dry-run"
        try:
            logger.debug(f"Dry-run payload for {trade['symbol']}: {json.dumps(payload, indent=2)}")
            response = httpx.post(url, json=payload, headers=headers, timeout=5)
            logger.info(f"Dry-run HTTP response: {response.status_code} {response.reason_phrase}")
            logger.debug(f"Dry-run response body: {response.text}")
            response_data = response.json()
            logger.debug(f"Dry-run response for {trade['symbol']}: {json.dumps(response_data, indent=2)}")
            if response.status_code in (200, 201):
                # Log all margin-related fields for debugging
                buying_power_effect = response_data.get("data", {}).get("buying-power-effect", {})
                logger.debug(f"Margin fields in dry-run response: {json.dumps(buying_power_effect, indent=2)}")
                
                # Try different margin fields in order of preference
                margin = None
                for field in ["change-in-margin-requirement", "isolated-order-margin-requirement"]:
                    margin = buying_power_effect.get(field)
                    if margin is not None:
                        logger.debug(f"Using margin field '{field}': {margin}")
                        break
                
                if margin is None:
                    logger.error(f"No change-in-margin-requirement in dry-run response for {trade['symbol']}")
                    raise ValueError("No change-in-margin-requirement in response")
                try:
                    margin_per_contract = float(margin) / int(trade.get("quantity", 1))
                except (ValueError, TypeError) as e:
                    logger.error(f"Invalid margin value in dry-run for {trade['symbol']}: {margin}, error: {str(e)}")
                    raise ValueError("Invalid margin from dry-run")
                if margin_per_contract <= 0:
                    logger.error(f"Invalid margin from dry-run for {trade['symbol']}: {margin_per_contract}")
                    raise ValueError("Invalid margin from dry-run")
                logger.debug(f"Margin per contract from dry-run for {trade['symbol']}: {margin_per_contract:.2f}")
                return margin_per_contract
            logger.error(f"Dry-run failed for {trade['symbol']}: {response_data}")
            raise ValueError(f"Dry-run failed: {response_data.get('error', {}).get('message', 'Unknown error')}")
        except (httpx.RequestError, json.JSONDecodeError, KeyError) as e:
            logger.error(f"Error in dry-run validation for {trade['symbol']}: {str(e)}")
            raise

    def place_order(self, account_number, trade, staging_mode=False):
        logger.debug(f"Received trade data for place_order: {json.dumps(trade)}")
        logger.info(f"Placing order for {trade.get('symbol')} with ask_price: ${trade.get('ask_price')} (staging_mode: {staging_mode})")
        if not trade.get("action"):
            logger.error(f"Missing or invalid 'action' in trade data: {trade}")
            raise ValueError("'action' is required in trade data")
        
        payload = {
            "account-number": account_number,
            "order-type": "Limit",
            "price": "5.00" if staging_mode else str(trade.get("ask_price", 5.00)),
            "price-effect": "Credit" if trade["action"] == "Sell to Open" else "Debit",
            "time-in-force": "Day",
            "underlying-symbol": self._normalize_ticker(trade.get("underlying", "")),
            "underlying-instrument-type": "Equity Option",
            "legs": [
                {
                    "instrument-type": "Equity Option",
                    "symbol": self._normalize_symbol(trade.get("symbol", "")),
                    "quantity": int(trade.get("quantity", 1)),
                    "action": trade["action"]
                }
            ]
        }
        logger.debug(f"Placing order with payload: {json.dumps(payload, indent=2)}")
        
        headers = {
            "Authorization": f"Bearer {self.get_access_token()}",
            "Content-Type": "application/json",
            "User-Agent": self.user_agent,
            "Accept-Version": "20250812",
            "Accept": "application/json"
        }
        url = f"{self.api_host}/accounts/{account_number}/orders"
        try:
            response = httpx.post(url, json=payload, headers=headers, timeout=5)
            logger.info(f"Order placement HTTP response: {response.status_code} {response.reason_phrase}")
            logger.debug(f"Order placement response body: {response.text}")
            response_data = response.json()
            logger.debug(f"Full order response: {json.dumps(response_data, indent=2)}")
            if response.status_code in (200, 201):
                order_id = (response_data.get("order-id") or 
                            response_data.get("orderId") or 
                            response_data.get("id") or 
                            response_data.get("order", {}).get("id") or 
                            response_data.get("order-id", {}).get("value") or 
                            response_data.get("data", {}).get("id") or 
                            response_data.get("data", {}).get("order", {}).get("id"))
                if order_id:
                    logger.info(f"Order placed for {trade.get('symbol', 'N/A')}. Order ID: {order_id}")
                    return order_id
                else:
                    logger.error(f"No recognizable order ID in response: {json.dumps(response_data)}")
                    raise ValueError("No order ID returned in response")
            else:
                logger.error(f"Order placement failed: {json.dumps(response_data, indent=2)}")
                raise ValueError(f"Failed to place order: {response_data.get('error', {}).get('message', 'Unknown error')}")
        except httpx.RequestError as e:
            logger.error(f"Network error placing order for {trade.get('symbol', 'N/A')}: {str(e)}")
            raise