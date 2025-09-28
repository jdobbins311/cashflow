# CCF_runner.py - Cross-Platform Email-Based Trading System
#
# This module provides a cross-platform trading system that:
# - Automatically detects Windows vs iPad environment
# - Fetches trade signals from email
# - Processes and validates trades
# - Places orders via Tastytrade API
# - Provides CLI interface on Windows, GUI on iPad
#
# Usage:
#   python CCF_runner.py                    # Auto-detect platform
#   python CCF_runner.py --config ccf_config.json  # Custom config
#   python CCF_runner.py --dry-run          # Test mode (staging)
#   python CCF_runner.py --verbose          # Debug logging
#
# Configuration:
# .py, email_fetcher.py, token_manager.py, utils.py

from datetime import datetime
import logging
import json
import time
from typing import List, Dict
import os
import sys

# Try to import dotenv, but make it optional for iPad
try:
    from dotenv import load_dotenv
    DOTENV_AVAILABLE = True
except ImportError:
    DOTENV_AVAILABLE = False
    # Create a dummy load_dotenv function for iPad
    def load_dotenv(file=None):
        if file and os.path.exists(file):
            # Manually load env.txt file on iPad
            with open(file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        key, value = line.split('=', 1)
                        os.environ[key.strip()] = value.strip()
        return True

# Detect if running on iPad (Pythonista)
IS_IPAD = False
try:
    import ui
    import console
    IS_IPAD = True
    # On iPad/Pythonista, ensure current directory is in Python path
    try:
        current_dir = os.getcwd()
        if current_dir not in sys.path:
            sys.path.insert(0, current_dir)
    except (OSError, PermissionError) as e:
        if IS_IPAD:
            print(f"iPad path setup warning (expected): {e}")
        # If we can't get cwd, try to add the script directory
        try:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            if script_dir not in sys.path:
                sys.path.insert(0, script_dir)
        except (OSError, PermissionError) as e2:
            if IS_IPAD:
                print(f"iPad script path setup warning (expected): {e2}")
            # If all else fails, just continue - modules should still be importable
            pass
except ImportError:
    pass

# Import modules after path setup for iPad compatibility
try:
    from trade_runner import validate_and_place_trades
    from email_fetcher import get_parsed_trades
    MODULES_AVAILABLE = True
except Exception as e:
    error_msg = f"IMPORT FAILURE: {type(e).__name__}: {e}"
    print(error_msg)
    try:
        with open("import_error.log", "w") as f:
            f.write(error_msg + "\n")
            f.write(f"Failed to import required modules: {type(e).__name__}: {e}\n")
    except:
        pass  # If file writing fails, just continue
    print(f"Failed to import required modules: {type(e).__name__}: {e}")
    print(f"Warning: Could not import required modules: {e}")
    print("This may be due to iPad path restrictions. Trying alternative import method...")
    MODULES_AVAILABLE = False
    
    # Try importing with explicit relative imports
    try:
        import trade_runner
        import email_fetcher
        MODULES_AVAILABLE = True
    except Exception as e2:
        print(f"Alternative import also failed: {e2}")
        MODULES_AVAILABLE = False

logger = logging.getLogger(__name__)

class CCFRunner:
    def __init__(self):
        self.config = self._load_config()
        self.setup_logging(self.config.get("LOG_LEVEL", "INFO"))
        logger.debug("Initializing CCF_runner.py")

    def _load_config(self) -> Dict:
        """Load configuration from .env file (Windows) or env.txt (iPad), with fallback to config files."""
        # Load environment file - use different name for iPad since .env files may not work properly
        if IS_IPAD:
            # On iPad/Pythonista, look for env.txt instead of .env
            env_file = "env.txt"
            if os.path.exists(env_file):
                load_dotenv(env_file)
                logger.info(f"Loaded configuration from {env_file} (iPad mode)")
            else:
                logger.warning(f"iPad mode: {env_file} not found, trying .env as fallback")
                load_dotenv()
        else:
            # On Windows, use standard .env file
            load_dotenv()
        
        # Check for command-line specified config file
        custom_config_file = os.getenv('CCF_CONFIG_FILE')
        if custom_config_file and os.path.exists(custom_config_file):
            try:
                with open(custom_config_file, "r") as f:
                    config = json.load(f)
                logger.info(f"Loaded configuration from {custom_config_file}")
                return config
            except Exception as e:
                logger.error(f"Failed to load custom config {custom_config_file}: {e}")
        
        # Determine staging mode: use $5.00 prices unless explicitly in production mode
        production_mode_env = os.getenv('CCF_PRODUCTION_MODE', 'False').lower()
        production_mode = production_mode_env in ('1', 'true', 'yes', 'on')
        staging_mode = not production_mode  # Use staging mode (fixed $5.00) unless in production
        
        config = {
            "TT_ACCOUNT": os.getenv("TT_ACCOUNT"),
            "TT_REFRESH_TOKEN": os.getenv("TT_REFRESH_TOKEN"),
            "TT_CLIENT_ID": os.getenv("TT_CLIENT_ID"),
            "TT_CLIENT_SECRET": os.getenv("TT_CLIENT_SECRET"),
            "EMAIL_ADDRESS": os.getenv("EMAIL_ADDRESS"),
            "EMAIL_PASSWORD": os.getenv("EMAIL_PASSWORD"),
            "IMAP_HOST": os.getenv("IMAP_HOST"),
            "SUBJECT_FILTER": os.getenv("SUBJECT_FILTER"),
            "STAGING_MODE": staging_mode,
            "CCF_PRODUCTION_MODE": production_mode,
            "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO"),
            "FIXED_MARGIN_CEILING": float(os.getenv("FIXED_MARGIN_CEILING", "6000.00")),
            "MAX_CONTRACTS": int(os.getenv("MAX_CONTRACTS", "15"))
        }
        
        # Check for missing required values and try to load from config files as fallback
        missing_keys = [k for k, v in config.items() if v is None and k not in ["STAGING_MODE", "CCF_PRODUCTION_MODE"]]
        if missing_keys:
            logger.warning(f"Missing .env values for: {missing_keys}, trying config files fallback")
            
            # Try ccf_config.json first (CCF_runner specific), then config.json
            config_files = ["ccf_config.json", "config.json"]
            for config_file in config_files:
                if os.path.exists(config_file):
                    try:
                        with open(config_file, "r") as f:
                            json_config = json.load(f)
                        for key in missing_keys:
                            if key in json_config:
                                config[key] = json_config[key]
                                logger.debug(f"Loaded {key} from {config_file}")
                        break  # Stop after first successful config file
                    except Exception as e:
                        logger.error(f"Failed to load {config_file}: {e}")
                        continue
        
        logger.debug(f"Loaded config: {config}")
        return config

    def setup_logging(self, log_level_str: str = "INFO"):
        """Configure logging based on the LOG_LEVEL setting."""
        # Convert string log level to logging level
        log_level_map = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL
        }
        log_level = log_level_map.get(log_level_str.upper(), logging.INFO)
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(log_level)
        
        # Remove any existing handlers to avoid duplicates
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # Add console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        console_handler.setLevel(log_level)  # Use the configured log level
        root_logger.addHandler(console_handler)
        
        # Add file handler (skip on iPad due to permission restrictions)
        try:
            os.makedirs("logs", exist_ok=True)
            file_handler = logging.FileHandler("logs/ccf_runner.log")
            file_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
            file_handler.setLevel(log_level)  # Use the configured log level
            root_logger.addHandler(file_handler)
        except (PermissionError, OSError) as e:
            if IS_IPAD:
                logger.warning(f"File logging disabled on iPad due to permission restrictions: {e}")
            else:
                logger.error(f"Failed to setup file logging: {e}")
                raise
        
        # Suppress verbose logging from libraries (keep at WARNING regardless of global level)
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("httpcore").setLevel(logging.WARNING)
        logging.getLogger("urllib3").setLevel(logging.WARNING)

    def fetch_trades(self) -> List[Dict]:
        """Fetch trades from email using email_runner."""
        logger.info("Processing emails for trades")
        try:
            trades = get_parsed_trades(
                self.config["EMAIL_ADDRESS"],
                self.config["EMAIL_PASSWORD"],
                self.config["IMAP_HOST"],
                self.config["SUBJECT_FILTER"]
            )
            logger.info(f"get_parsed_trades returned {len(trades)} trades")
            for trade in trades:
                logger.debug(f"Fetched trade: {trade}")
            return trades
        except PermissionError as e:
            if IS_IPAD:
                logger.error(f"Network access blocked on iPad: {e}")
                logger.info("💡 iPad Tip: Check that you have internet connection and email credentials are correct")
                return []
            else:
                logger.error(f"Permission error accessing email: {e}")
                raise
        except Exception as e:
            logger.error(f"Failed to fetch trades from email: {e}")
            return []

    def run(self):
        """Main execution method - check for trades once and process if found."""
        import io
        import logging
        
        # Capture log output
        log_capture = io.StringIO()
        handler = logging.StreamHandler(log_capture)
        handler.setLevel(logging.DEBUG)
        formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s')
        handler.setFormatter(formatter)
        
        # Add handler to root logger
        root_logger = logging.getLogger()
        root_logger.addHandler(handler)
        
        try:
            logger.debug("Starting main execution")
            try:
                cwd = os.getcwd()
                logger.info(f"Starting CCF pipeline. Working directory: {cwd}")
            except (OSError, PermissionError) as e:
                if IS_IPAD:
                    logger.info("Starting CCF pipeline. Working directory: [iPad restricted]")
                else:
                    logger.info(f"Starting CCF pipeline. Working directory: [error: {e}]")
            
            # Check for trades once
            logger.info("Checking for new trade emails...")
            trades = self.fetch_trades()
            
            if not trades:
                logger.info("No trades found - exiting")
                return {"trades_found": 0, "log": log_capture.getvalue()}
            
            logger.info(f"Found {len(trades)} trade(s)")
            for trade in trades:
                logger.info(f"Trade details: {trade}")
            
            # Process the trades
            logger.info(f"Processing {len(trades)} trades")
            try:
                placements = validate_and_place_trades(trades, self.config)
            except (OSError, PermissionError, ConnectionError) as e:
                if IS_IPAD and ("Operation not permitted" in str(e) or "Errno 1" in str(e)):
                    logger.error(f"🚫 iPad blocked API network operation: {e}")
                    logger.info("💡 iPad API Issue:")
                    logger.info("   - iPad blocked HTTP requests to Tastytrade API")
                    logger.info("   - This may be due to iPad security restrictions")
                    logger.info("   - Try using staging mode (no real trades) first")
                    return {"trades_found": len(trades), "error": "iPad blocked API access", "log": log_capture.getvalue()}
                else:
                    logger.error(f"API connection error: {e}")
                    raise
            except Exception as e:
                logger.error(f"Failed to process trades: {e}")
                return {"trades_found": len(trades), "error": str(e), "log": log_capture.getvalue()}
            
            # Save snapshot (skip on iPad due to permission restrictions)
            try:
                snapshot = {
                    "timestamp": time.time(),
                    "trades": trades,
                    "placements": placements
                }
                snapshot_path = f"logs/sim_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
                with open(snapshot_path, "w") as f:
                    json.dump(snapshot, f, indent=2)
                logger.debug(f"Snapshot saved: {snapshot_path}")
            except (PermissionError, OSError) as e:
                if IS_IPAD:
                    logger.warning(f"Snapshot saving disabled on iPad due to permission restrictions: {e}")
                else:
                    logger.error(f"Failed to save snapshot: {e}")
                    raise
            logger.info("Pipeline completed successfully - exiting")
            return {"trades_found": len(trades), "placements": len(placements), "log": log_capture.getvalue()}
            
        finally:
            # Remove the handler
            root_logger.removeHandler(handler)

if IS_IPAD:
    # iPad GUI mode
    class CCFRunnerView(ui.View):
        def __init__(self):
            self.background_color = 'white'
            self.setup_ui()
            self.runner = CCFRunner()

        def setup_ui(self):
            # Title
            title = ui.Label()
            title.text = '🚀 CCF Runner - iPad'
            title.font = ('<system-bold>', 20)
            title.alignment = ui.ALIGN_CENTER
            title.frame = (20, 40, 340, 30)
            self.add_subview(title)

            # Status display
            self.status_label = ui.TextView()
            self.status_label.text = 'Ready to check for trades'
            self.status_label.font = ('<system>', 14)
            self.status_label.editable = False
            self.status_label.frame = (20, 80, 340, 60)
            self.add_subview(self.status_label)

            # Run CCF button
            run_button = ui.Button()
            run_button.title = '🔍 Check for Trades'
            run_button.font = ('<system-bold>', 16)
            run_button.background_color = (0.2, 0.6, 1.0, 1.0)
            run_button.tint_color = 'white'
            run_button.frame = (20, 150, 340, 50)
            run_button.action = self.run_ccf
            self.add_subview(run_button)

            # Copy log button
            copy_button = ui.Button()
            copy_button.title = '📋 Copy Log'
            copy_button.font = ('<system>', 14)
            copy_button.background_color = (0.8, 0.8, 0.8, 1.0)
            copy_button.tint_color = 'black'
            copy_button.frame = (20, 210, 100, 35)
            copy_button.action = self.copy_log
            self.add_subview(copy_button)

            # Log display
            self.log_view = ui.TextView()
            self.log_view.text = 'Results will appear here...\n\nTo copy debug output: tap and hold to select all text, then copy.'
            self.log_view.font = ('<system>', 12)
            self.log_view.editable = True  # Allow editing to enable text selection and copying
            self.log_view.frame = (130, 210, 230, 210)
            self.add_subview(self.log_view)

            # Last run label
            self.last_run_label = ui.Label()
            self.last_run_label.text = 'Last run: Never'
            self.last_run_label.font = ('<system>', 12)
            self.last_run_label.text_color = (0.5, 0.5, 0.5, 1.0)
            self.last_run_label.frame = (20, 430, 340, 20)
            self.add_subview(self.last_run_label)

        def run_ccf(self, sender):
            """Run CCF trading check"""
            try:
                self.status_label.text = '🔄 Checking for trades...'
                sender.enabled = False
                sender.title = '⏳ Processing...'

                # Run the trading logic
                results = self.runner.run()

                # Update UI with results
                if results and 'trades_found' in results:
                    if results['trades_found'] > 0:
                        self.status_label.text = f"✅ Found and processed {results['trades_found']} trade(s)"
                    else:
                        self.status_label.text = "ℹ️ No new trades found"

                # Show log
                log_text = ""
                if 'log' in results:
                    log_text = results['log']
                elif 'error' in results:
                    log_text = f"Error: {results['error']}"
                
                self.log_view.text = log_text
                self.last_run_label.text = f'Last run: {datetime.now().strftime("%H:%M:%S")}'

            except Exception as e:
                import traceback
                tb_str = traceback.format_exc()
                
                self.status_label.text = f'💥 Error: {str(e)}'
                
                # Show error info in log view
                self.log_view.text = f"Error: {str(e)}\n\nTraceback:\n{tb_str}"

            finally:
                sender.enabled = True
                sender.title = '🔍 Check for Trades'

        def copy_log(self, sender):
            """Copy log text to clipboard"""
            try:
                import clipboard
                clipboard.set(self.log_view.text)
                # Show feedback
                original_title = sender.title
                sender.title = '✅ Copied!'
                sender.background_color = (0.2, 0.8, 0.2, 1.0)  # Green
                # Reset after 1 second
                def reset_button():
                    sender.title = original_title
                    sender.background_color = (0.8, 0.8, 0.8, 1.0)
                import ui
                ui.delay(reset_button, 1.0)
            except ImportError:
                # Fallback if clipboard not available
                sender.title = '❌ No clipboard'
                def reset_button():
                    sender.title = '📋 Copy Log'
                import ui
                ui.delay(reset_button, 2.0)

    def ipad_main():
        """iPad GUI main function"""
        try:
            console.clear()
        except (OSError, PermissionError) as e:
            print(f"Console clear failed (iPad restriction): {e}")
        print("🚀 CCF Runner - iPad Edition")
        print("Running in GUI mode...")

        view = CCFRunnerView()
        view.present('fullscreen', hide_title_bar=True)

    # Run iPad version
    ipad_main()

else:
    # Windows command-line mode
    def main():
        """Windows command-line main function"""
        import argparse

        parser = argparse.ArgumentParser(description='CCF Email-Based Trading System')
        parser.add_argument('--config', help='Path to custom config file')
        parser.add_argument('--dry-run', action='store_true', help='Run in dry-run mode (no actual trades)')
        parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')

        args = parser.parse_args()

        # Override config file if specified
        if args.config:
            os.environ['CCF_CONFIG_FILE'] = args.config

        # Override log level if verbose
        if args.verbose:
            os.environ['LOG_LEVEL'] = 'DEBUG'

        # Override production mode for dry-run
        if args.dry_run:
            os.environ['CCF_PRODUCTION_MODE'] = 'False'

        runner = CCFRunner()
        results = runner.run()

        # Print results for command line
        if results and 'trades_found' in results:
            if results['trades_found'] > 0:
                print(f"✅ Successfully processed {results['trades_found']} trade(s)")
            else:
                print("ℹ️ No new trades found")

        if results and 'log' in results:
            print("\nDetailed log:")
            print(results['log'])

    if __name__ == "__main__":
        main()