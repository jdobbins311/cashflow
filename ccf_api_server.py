# ccf_api_server.py - PythonAnywhere Cloud API for CCF Trading System
#
# This Flask API server runs on PythonAnywhere and provides HTTP endpoints
# for triggering CCF trades from Windows/iPad clients.
#
# Endpoints:
#   GET  /health        - Health check
#   POST /run           - Trigger CCF pipeline
#   GET  /status        - Get system status
#   GET  /logs          - Get recent logs
#
# Usage:
#   python ccf_api_server.py
#
# Environment Variables:
#   CCF_API_KEY         - API key for authentication
#   CCF_CONFIG_FILE     - Path to config file
#   FLASK_ENV          - Flask environment (development/production)

from flask import Flask, request, jsonify
from datetime import datetime
import logging
import json
import os
import sys
from typing import Dict, Any
import traceback

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import CCF components
from CCF_runner import CCFRunner

app = Flask(__name__)

# Simple CORS support for iPad client
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization,X-API-Key')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('ccf_api.log')
    ]
)
logger = logging.getLogger(__name__)

# Global variables
ccf_runner = None
last_run_result = None
last_run_time = None

def init_ccf_runner():
    """Initialize the CCF runner"""
    global ccf_runner
    try:
        logger.info("Initializing CCF Runner...")
        ccf_runner = CCFRunner()
        logger.info("CCF Runner initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize CCF Runner: {e}")
        return False

def require_api_key(f):
    """Decorator to require API key authentication"""
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key') or request.args.get('api_key')
        expected_key = os.getenv('CCF_API_KEY')

        if expected_key and api_key != expected_key:
            return jsonify({'error': 'Invalid API key'}), 401

        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })

@app.route('/status', methods=['GET'])
@require_api_key
def get_status():
    """Get system status"""
    global last_run_result, last_run_time

    status = {
        'initialized': ccf_runner is not None,
        'last_run_time': last_run_time.isoformat() if last_run_time else None,
        'last_run_result': last_run_result
    }

    return jsonify(status)

@app.route('/run', methods=['POST'])
@require_api_key
def run_ccf():
    """Trigger CCF pipeline execution"""
    global ccf_runner, last_run_result, last_run_time

    if not ccf_runner:
        return jsonify({'error': 'CCF Runner not initialized'}), 500

    try:
        logger.info("API: Triggering CCF pipeline execution")

        # Run the CCF pipeline
        result = ccf_runner.run()

        # Store result
        last_run_result = result
        last_run_time = datetime.now()

        logger.info(f"API: CCF pipeline completed. Found {result.get('trades_found', 0)} trades")

        return jsonify({
            'success': True,
            'result': result,
            'timestamp': last_run_time.isoformat()
        })

    except Exception as e:
        error_msg = f"CCF pipeline failed: {str(e)}"
        logger.error(f"API: {error_msg}")
        logger.error(traceback.format_exc())

        return jsonify({
            'success': False,
            'error': error_msg,
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/logs', methods=['GET'])
@require_api_key
def get_logs():
    """Get recent logs"""
    try:
        # Read the last N lines from the log file
        log_file = 'ccf_api.log'
        if os.path.exists(log_file):
            with open(log_file, 'r') as f:
                lines = f.readlines()
                # Return last 100 lines
                recent_logs = ''.join(lines[-100:])
        else:
            recent_logs = "No logs available"

        return jsonify({
            'logs': recent_logs,
            'timestamp': datetime.now().isoformat()
        })

    except Exception as e:
        return jsonify({'error': f'Failed to read logs: {str(e)}'}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

# Initialize CCF runner when module is loaded (for WSGI)
init_ccf_runner()

if __name__ == '__main__':
    # Get port from environment or default to 5000
    port = int(os.getenv('PORT', 5000))

    logger.info(f"Starting CCF API Server on port {port}")
    app.run(host='0.0.0.0', port=port, debug=os.getenv('FLASK_ENV') == 'development')