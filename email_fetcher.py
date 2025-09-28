# email_fetcher.py

import logging
import re
import imaplib
import email
from datetime import datetime
from email.utils import parsedate_to_datetime

# Try to import BeautifulSoup, make it optional for iPad
try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False
    print("BeautifulSoup not available, HTML parsing will be limited")

# Try to import tenacity, make it optional
try:
    from tenacity import retry, stop_after_attempt, wait_fixed
    TENACITY_AVAILABLE = True
except ImportError:
    TENACITY_AVAILABLE = False
    # Create dummy decorators
    def retry(*args, **kwargs):
        def decorator(func):
            return func
        return decorator
    def stop_after_attempt(*args):
        return lambda func: func
    def wait_fixed(*args):
        return lambda func: func
    print("Tenacity not available, retry logic disabled")

from trade_parser import parse_trade_lines

# Initialize logger
logger = logging.getLogger(__name__)

def test_email_connection(email_address, password, imap_host=None):
    """Test email connection and provide diagnostic information."""
    imap_host = imap_host or "mail.hover.com"
    logger.info(f"Testing email connection to {imap_host}")

    try:
        # Test basic connectivity first
        import socket
        logger.info("Testing basic network connectivity...")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        result = sock.connect_ex((imap_host, 993))
        sock.close()

        if result != 0:
            logger.warning(f"Port 993 blocked or unreachable on {imap_host}")
        else:
            logger.info(f"Port 993 is reachable on {imap_host}")

        # Try to connect
        conn = connect_to_mailbox(email_address, password, imap_host)
        conn.select("inbox")
        status, mailbox_info = conn.status("inbox", "(MESSAGES RECENT)")
        logger.info(f"Mailbox status: {mailbox_info}")
        conn.logout()
        logger.info("Email connection test successful!")
        return True

    except Exception as e:
        logger.error(f"Email connection test failed: {str(e)}")
        logger.info("Troubleshooting suggestions:")
        logger.info("1. Check if PythonAnywhere allows outbound connections to port 993")
        logger.info("2. Try using port 143 with STARTTLS instead")
        logger.info("3. Consider using a different email provider with better cloud support")
        logger.info("4. Check if you need to whitelist PythonAnywhere's IP addresses")
        return False

def _connect_with_starttls(imap_host):
    """Connect using STARTTLS upgrade."""
    conn = imaplib.IMAP4(imap_host, 143, timeout=30)
    conn.starttls()
    return conn

def connect_to_mailbox(email_address, password, imap_host=None):
    """Establish IMAP connection with PythonAnywhere-specific handling."""
    imap_host = imap_host or "mail.hover.com"
    logger.info(f"Connecting to IMAP host: {imap_host} on port 993")

    # Check if running on iPad
    try:
        import ui
        IS_IPAD = True
    except ImportError:
        IS_IPAD = False

    # Test basic network connectivity first (skip on iPad due to sandboxing)
    if not IS_IPAD:
        try:
            import socket
            logger.info("Testing basic network connectivity...")
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            result = sock.connect_ex((imap_host, 993))
            sock.close()
            if result == 0:
                logger.info(f"Port 993 is reachable on {imap_host}")
            else:
                logger.warning(f"Port 993 blocked/unreachable on {imap_host}")
        except Exception as e:
            logger.warning(f"Network test failed: {str(e)}")
    else:
        logger.info("Skipping network connectivity test on iPad (sandboxing restrictions)")

    # PythonAnywhere-specific: Try multiple connection methods with longer timeouts
    # Prioritize SSL methods that work on iPad (try no-cert verify first due to sandboxing)
    connection_methods = [
        ("IMAP4_SSL_no_cert", lambda: _connect_ssl_no_verify(imap_host, timeout=60)),
        ("IMAP4_SSL_60s", lambda: imaplib.IMAP4_SSL(imap_host, 993, timeout=60)),
        ("IMAP4_SSL_30s", lambda: imaplib.IMAP4_SSL(imap_host, 993, timeout=30)),
        ("STARTTLS_60s", lambda: _connect_with_starttls(imap_host, timeout=60)),
        ("STARTTLS_30s", lambda: _connect_with_starttls(imap_host, timeout=30)),
    ]

    last_error = None
    for method_name, connect_func in connection_methods:
        try:
            logger.info(f"Trying {method_name} connection method...")
            conn = connect_func()
            logger.info(f"Authenticating with {email_address}...")
            conn.login(email_address, password)
            logger.info(f"[SUCCESS] Connected to {imap_host} using {method_name}")
            return conn
        except (OSError, PermissionError, ConnectionError, TimeoutError) as e:
            if IS_IPAD and ("Operation not permitted" in str(e) or "Errno 1" in str(e)):
                logger.warning(f"[BLOCKED] {method_name}: iPad blocked socket operation - {str(e)}")
                last_error = e
                continue
            else:
                logger.warning(f"[FAILED] {method_name}: {str(e)}")
                last_error = e
                continue
        except Exception as e:
            logger.warning(f"[FAILED] {method_name}: {str(e)}")
            last_error = e
            continue

    logger.error(f"🚫 All connection methods failed for {imap_host}")
    logger.error(f"Last error: {str(last_error)}")
    logger.info("💡 PythonAnywhere Tips:")
    logger.info("   - Check: https://help.pythonanywhere.com/pages/OutboundConnections/")
    logger.info("   - Try Gmail with app password instead of Hover")
    logger.info("   - Consider webhook approach for better reliability")
    logger.info("   - Added SSL certificate bypass - try again")
    raise last_error

def _connect_with_starttls(imap_host, timeout=30):
    """Connect using STARTTLS upgrade with timeout."""
    conn = imaplib.IMAP4(imap_host, 143, timeout=timeout)
    conn.starttls()
    return conn

def _connect_ssl_no_verify(imap_host, timeout=60):
    """Connect using SSL but skip certificate verification (PythonAnywhere workaround)."""
    import ssl
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    conn = imaplib.IMAP4_SSL(imap_host, 993, timeout=timeout, ssl_context=context)
    return conn

def search_trade_emails(conn, subject_filter: str, sender_filter: str = "support@tradesmith.com") -> list:
    """Searches for emails from the sender and filters subjects locally."""
    # Search for all emails from the last 7 days to allow testing with recent emails
    from datetime import datetime, timedelta
    since_date = (datetime.now() - timedelta(days=7)).strftime("%d-%b-%Y")
    query = f'FROM "{sender_filter}" SINCE "{since_date}"'
    logging.info(f"IMAP search query: {query}")
    status, messages = conn.search(None, query)
    if status != "OK":
        raise Exception(f"Failed to search inbox: {status} {messages}")
    
    email_ids = messages[0].split()
    filtered_ids = []
    for email_id in email_ids:
        status, data = conn.fetch(email_id, '(BODY[HEADER.FIELDS (SUBJECT)])')
        if status == "OK":
            msg = email.message_from_bytes(data[0][1])
            subject = msg.get("subject", "")
            if subject_filter.lower() in subject.lower():
                filtered_ids.append(email_id)
    logging.info(f"Found {len(filtered_ids)} email(s) matching subject '{subject_filter}' from last 7 days")
    return filtered_ids

def fetch_email_body(conn, email_id: str) -> str:
    """Fetches the email body (plain text or HTML)."""
    status, data = conn.fetch(email_id, "(RFC822)")
    if status != "OK":
        raise Exception(f"Failed to fetch email body: {status}")
    msg = email.message_from_bytes(data[0][1])
    for part in msg.walk():
        content_type = part.get_content_type()
        if content_type == "text/plain":
            return part.get_payload(decode=True).decode("utf-8", errors="ignore")
        elif content_type == "text/html":
            return part.get_payload(decode=True).decode("utf-8", errors="ignore")
    return ""

def extract_trade_lines(body: str) -> list[str]:
    """Extracts trade lines from the email body."""
    trade_lines = []
    if BS4_AVAILABLE and "<" in body:
        soup = BeautifulSoup(body, "html.parser")
        text = soup.get_text(separator="\n")
    else:
        text = body
    lines = text.splitlines()
    pattern = re.compile(r"Sell\s+([A-Z.]+)\s+\$([\d.]+)\s+(Put|PUT)\s+Expiring\s+([A-Za-z]+\s+\d{1,2},\s+\d{4})", re.IGNORECASE)
    for line in lines:
        line = line.strip()
        if pattern.match(line):
            trade_lines.append(line)
    logging.info(f"Extracted trade lines: {trade_lines}")
    if not trade_lines:
        logging.warning("No trade lines found in email body")
    return trade_lines

#@retry(stop=stop_after_attempt(3), wait=wait_fixed(5))
def fetch_latest_trade_email(email_address: str, password: str, imap_host: str, subject_filter: str) -> list[str]:
    """
    Fetches all new emails matching the sender and subject filter, and extracts trade lines.
    """
    logging.info(f"fetch_latest_trade_email called with host: {imap_host}")
    conn = connect_to_mailbox(email_address, password, imap_host)
    logging.info("connect_to_mailbox succeeded")
    conn.select("inbox")
    logging.info("conn.select succeeded")
    email_ids = search_trade_emails(conn, subject_filter, sender_filter="support@tradesmith.com")
    logging.info(f"search_trade_emails returned {len(email_ids)} email IDs")
    if not email_ids:
        logging.info("No matching trade emails found.")
        conn.logout()
        return []
    
    all_trade_lines = []
    for email_id in email_ids:
        try:
            status, data = conn.fetch(email_id, '(BODY[HEADER.FIELDS (DATE FROM SUBJECT)] RFC822)')
            if status == "OK":
                msg = email.message_from_bytes(data[0][1])
                email_date = parsedate_to_datetime(msg.get("date")).strftime("%Y-%m-%d %H:%M:%S")
                email_from = msg.get("from")
                email_subject = msg.get("subject", "")
                logging.info(f"Processing email tuple: Subject={email_subject}, From={email_from}, Date={email_date}")
            
            body = fetch_email_body(conn, email_id)
            trade_lines = extract_trade_lines(body)
            if trade_lines:
                all_trade_lines.extend(trade_lines)
                logging.info(f"Successfully processed email {email_id.decode()}")
        except Exception as e:
            logging.error(f"Failed to process email {email_id}: {e}")
            continue
    
    conn.logout()
    return all_trade_lines

def get_parsed_trades(email_address: str, password: str, imap_host: str, subject_filter: str) -> list:
    """Fetches and parses trade lines from the latest email."""
    raw_lines = fetch_latest_trade_email(email_address, password, imap_host, subject_filter)
    parsed_trades = parse_trade_lines(raw_lines)
    if parsed_trades:
        logging.info("Preview of parsed trades:")
        for trade in parsed_trades:
            logging.info(f"{trade}")
    else:
        logging.warning("No trades parsed")
    return parsed_trades