#!/usr/bin/env python3
# ccf_trigger.py - Windows Client for CCF PythonAnywhere API
#
# Simple command-line client to trigger CCF trades via PythonAnywhere API.
#
# Usage:
#   python ccf_trigger.py                    # Run CCF pipeline
#   python ccf_trigger.py --status          # Check system status
#   python ccf_trigger.py --logs            # View recent logs
#   python ccf_trigger.py --url <api_url>   # Specify API URL
#
# Environment Variables:
#   CCF_API_URL         - PythonAnywhere API URL (default: http://localhost:5000)
#   CCF_API_KEY         - API key for authentication

import requests
import json
import argparse
import sys
import os
from datetime import datetime

def get_api_url():
    """Get API URL from environment or use default"""
    return os.getenv('CCF_API_URL', 'http://localhost:5000')

def get_api_key():
    """Get API key from environment"""
    return os.getenv('CCF_API_KEY')

def make_request(endpoint, method='GET', data=None):
    """Make authenticated request to API"""
    url = f"{get_api_url()}{endpoint}"
    headers = {}

    api_key = get_api_key()
    if api_key:
        headers['X-API-Key'] = api_key

    try:
        if method == 'POST':
            response = requests.post(url, json=data, headers=headers, timeout=300)  # 5 minute timeout
        else:
            response = requests.get(url, headers=headers, timeout=30)

        response.raise_for_status()
        return response.json()

    except requests.exceptions.RequestException as e:
        print(f"❌ API request failed: {e}")
        return None

def run_ccf():
    """Trigger CCF pipeline execution"""
    print("🚀 Triggering CCF pipeline execution...")
    print(f"📡 API URL: {get_api_url()}")

    result = make_request('/run', method='POST')

    if result:
        if result.get('success'):
            trades_found = result.get('result', {}).get('trades_found', 0)
            print(f"✅ CCF pipeline completed successfully!")
            print(f"📊 Found and processed {trades_found} trade(s)")

            # Show log if available
            log_data = result.get('result', {}).get('log')
            if log_data:
                print("\n📝 Execution Log:")
                print("-" * 50)
                print(log_data)
                print("-" * 50)
        else:
            print(f"❌ CCF pipeline failed: {result.get('error', 'Unknown error')}")
    else:
        print("❌ Failed to get response from API")

def check_status():
    """Check system status"""
    print("📊 Checking CCF system status...")
    print(f"📡 API URL: {get_api_url()}")

    result = make_request('/status')

    if result:
        print("✅ System Status:")
        print(f"   Initialized: {result.get('initialized', False)}")

        last_run = result.get('last_run_time')
        if last_run:
            print(f"   Last Run: {last_run}")
        else:
            print("   Last Run: Never")

        last_result = result.get('last_run_result')
        if last_result:
            trades_found = last_result.get('trades_found', 0)
            print(f"   Last Result: {trades_found} trades found")
    else:
        print("❌ Failed to get status from API")

def show_logs():
    """Show recent logs"""
    print("📋 Fetching recent logs...")
    print(f"📡 API URL: {get_api_url()}")

    result = make_request('/logs')

    if result:
        logs = result.get('logs', 'No logs available')
        print("\n📝 Recent Logs:")
        print("=" * 60)
        print(logs)
        print("=" * 60)
    else:
        print("❌ Failed to get logs from API")

def health_check():
    """Check API health"""
    print("🏥 Checking API health...")
    print(f"📡 API URL: {get_api_url()}")

    result = make_request('/health')

    if result:
        print("✅ API is healthy:")
        print(f"   Status: {result.get('status')}")
        print(f"   Timestamp: {result.get('timestamp')}")
        print(f"   Version: {result.get('version')}")
    else:
        print("❌ API health check failed")

def main():
    parser = argparse.ArgumentParser(description='CCF PythonAnywhere API Client')
    parser.add_argument('--url', help='API URL (overrides CCF_API_URL env var)')
    parser.add_argument('--status', action='store_true', help='Check system status')
    parser.add_argument('--logs', action='store_true', help='Show recent logs')
    parser.add_argument('--health', action='store_true', help='Check API health')

    args = parser.parse_args()

    # Override URL if specified
    if args.url:
        os.environ['CCF_API_URL'] = args.url

    # Check if API key is set
    if not get_api_key():
        print("⚠️  Warning: CCF_API_KEY environment variable not set")
        print("   API requests may fail if authentication is required")

    # Determine action
    if args.status:
        check_status()
    elif args.logs:
        show_logs()
    elif args.health:
        health_check()
    else:
        # Default action: run CCF
        run_ccf()

if __name__ == '__main__':
    main()