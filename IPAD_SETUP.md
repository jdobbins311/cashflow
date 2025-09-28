# CCF Runner - iPad Setup Guide

Run the complete CCF trading system dire**Final recommendation: Try running the system directly first!** 🚀

**⚠️ SKIP PACKAGE INSTALLATION - YOUR PYTHONISTA CAN'T USE STAP OR PIP**

Since StaTap and pip don't work in your Pythonista version, **don't waste time on package in**"Error: [Errno 1] Operation not permitted" when checking for trades:**
- **This is an iPad network restriction!** iPad blocks certain network operations for security.
- **Possible causes:**
  - Email IMAP connection blocked
  - Tastytrade API HTTP requests blocked
  - Socket operations restricted by iPad sandboxing
- **Solution:** The system automatically detects and handles these errors
- **What to expect:** Clear error messages explaining the iPad limitation
- **Try staging mode first:** Set `CCF_PRODUCTION_MODE=False` in env.txt to test without API callstion**. The system is designed to run with Python's built-in libraries only.

**Go directly to step 5: Test the system by running CCF_runner.py**using Pythonista! The system automatically detects the iPad environment and provides a touch-friendly GUI interface.

## Requirements

- **iPad** (iOS 12.0 or later)
- **Pythonista 3** app ($9.99) - https://apps.apple.com/us/app/pythonista-3/id1085978097
  - Must be Pythonista 3.3 or later for pip support
- **Internet connection** for email and trading APIs
- **StaTap** (optional - built into some Pythonista versions for GUI package management, may need separate purchase/installation)

## Setup Instructions

### 1. Install Pythonista
- Download from App Store: https://apps.apple.com/us/app/pythonista-3/id1085978097
- **Must be Pythonista 3.3 or later** for pip support
- Check your version: Open Pythonista → Settings (gear icon) → About

### 2. Verify Pythonista Version
- Open Pythonista
- Tap the **gear icon ⚙️** (Settings)
- Check the version number
- If below 3.3, update Pythonista from the App Store

### 2. Copy Files to Pythonista
You need to copy these files from your computer to Pythonista:

**Required Files:**
- `CCF_runner.py` (main cross-platform app - auto-detects iPad)
- `email_fetcher.py` (email processing)
- `trade_runner.py` (trade execution logic)
- `token_manager.py` (Tastytrade authentication)
- `utils.py` (utility functions)
- `occ_symbol_builder.py` (option symbol generation)
- `trade_parser.py` (trade signal parsing)
- `env.txt` (your configuration file - renamed from .env)

**How to copy:**
1. Email the files to yourself as attachments
2. Open email on iPad
3. Tap and hold each file → "Share" → "Pythonista"
4. Files will appear in Pythonista's file browser

**Important:** The code has been updated multiple times for iPad compatibility. Make sure you copy the **latest versions** of **ALL files** from your computer to Pythonista, especially `CCF_runner.py`, `token_manager.py`, `utils.py`, `email_fetcher.py`, `trade_runner.py`, and all other .py files.

**Package Requirements:**
- **Required:** `httpx` or `requests` (HTTP client - system uses whichever is available)
- **Optional:** `beautifulsoup4` (HTML parsing - system falls back to plain text if missing)
- **Optional:** `tenacity` (retry logic - system works without it)

### 3. Configure Credentials
**Before copying to iPad, configure your credentials:**

1. On your computer, edit the `.env` file with your actual credentials
2. **Rename `.env` to `env.txt`** (Pythonista doesn't handle `.` prefix files well)
3. Copy `env.txt` to Pythonista along with other files

Your `env.txt` file should contain:

### 4. Install Required Libraries

**🎯 RECOMMENDED: Try running WITHOUT packages first!**

The system can work with **zero external packages** using Python's built-in libraries. This is often the easiest solution for Pythonista.

**Quick Test:**
1. Copy all files to Pythonista (steps 1-3 above)
2. Open `CCF_runner.py` 
3. Tap play button ▶️
4. **If it works, you're done!** 🎉
5. If it fails with specific errors, only then install the missing packages

**Since StaTap and pip don't work in your Pythonista version, the system is designed to run with ZERO external packages using Python's built-in libraries.**

**Final recommendation: Try running the system directly first!** 🚀

**❌ Script Editor (Causes SyntaxError):**
- Shows file names in tabs at top
- Shows code with line numbers  
- Used for writing .py files
- **Running `pip install` here = SYNTAX ERROR**

**✅ Interactive Console (Where pip works):**
- Shows `>>>` prompt at bottom
- No file tabs visible
- Used for running commands
- **Running `pip install` here = SUCCESS**

**How to get to console:**
1. If you see file tabs → tap console icon (bottom toolbar `>_`)
2. If you see `>>>` → you're good!
3. If you see code → tap console icon again

**⚠️ IMPORTANT: Use the INTERACTIVE CONSOLE for pip commands, NOT the script editor!**

1. **Open Pythonista Console (NOT the script editor):**
   - In Pythonista, tap the **console icon** (bottom toolbar - looks like `>_` or a terminal icon)
   - This opens the **interactive Python console**
   - **You should see a `>>>` prompt at the bottom**
   - If you don't see `>>>`, tap the console icon again or restart Pythonista

2. **Verify You're in the Right Place:**
   - **Script Editor**: Shows file names in tabs, code with line numbers, no `>>>`
   - **Interactive Console**: Shows `>>>` prompt, command history, no file tabs
   - **Ready console looks like**: `>>>` with a blinking cursor after it
   - If you see file tabs or code, you're in the wrong place!

3. **Test that you're in the console:**
   ```python
   print("Success! You're in the console.")
   ```
   - Should work immediately if you're in the right place

4. **Test pip:**
   ```python
   pip --version
   ```
   - Should show pip version, not syntax error

5. **Install Packages in the Console:**
   - Make sure you see `>>>` before typing
   - Try this command first:
   ```python
   import sys; print(sys.version)
   ```
   - If that works, try pip:
   ```python
   pip install httpx
   ```
   - If pip fails, try alternative installation methods below

**Alternative Installation Methods (if pip doesn't work):**

**Method A: Use StaTap (Pythonista's Built-in Package Manager)**

**How to access StaTap:**

1. **Open Pythonista main screen**
2. **Tap the settings/menu button:**
   - Usually a **wrench icon ⚙️** or **gear icon** in the top-right corner
   - Sometimes it's under a **menu button** (three dots ⋮)

3. **Look for "StaTap" in the menu:**
   - It might be listed as "StaTap" or "Package Manager"
   - If you don't see it, StaTap is not available in your Pythonista version

4. **If StaTap opens:**
   - Tap **"Available"** tab
   - Search for packages: `httpx`, `beautifulsoup4`, `tenacity`
   - Tap **"Install"** for each package

**Note:** StaTap is an optional extension that may not be installed in your Pythonista version.

**Method B: Manual PyPI Wheel Downloads**

1. **Check your Python version in Pythonista:**
   - Open Pythonista console
   - Run: `import sys; print(sys.version)`
   - Note the version (e.g., "3.8.5" or "3.9.2")

2. **On your computer, go to PyPI:**
   - httpx: https://pypi.org/project/httpx/#files
   - beautifulsoup4: https://pypi.org/project/beautifulsoup4/#files
   - tenacity: https://pypi.org/project/tenacity/#files
   - requests: https://pypi.org/project/requests/#files

3. **Download the correct wheel file:**
   - Look for files ending in `.whl`
   - Match your Python version:
     - Python 3.8: `cp38`
     - Python 3.9: `cp39` 
     - Python 3.10: `cp310`
   - Also match your platform: `none-any` or `macosx` (iPad uses `none-any`)
   - Example: `httpx-0.25.2-py3-none-any.whl`

4. **Transfer to iPad:**
   - Email the .whl files to yourself as attachments
   - Open email on iPad and download/save attachments
   - Or use AirDrop, iCloud Drive, Dropbox, etc.

5. **Find the file path on iPad:**
   - After downloading, the file is usually in your Downloads folder
   - In Pythonista console, you can check: `import os; print(os.listdir('.'))`
   - Or navigate to the file in Pythonista's file browser

6. **Install on Pythonista:**
   - In Pythonista console with `>>>` prompt:
   ```python
   pip install Downloads/filename.whl
   ```
   - If that doesn't work, try the full path or move file to Pythonista directory

**Quick Wheel Reference (most common):**
- **httpx**: `httpx-0.25.2-py3-none-any.whl`
- **beautifulsoup4**: `beautifulsoup4-4.12.2-py3-none-any.whl`
- **tenacity**: `tenacity-8.2.3-py3-none-any.whl`
- **requests**: `requests-2.31.0-py3-none-any.whl`

These `py3-none-any.whl` files should work on most Pythonista versions.

**Method D: Skip External Packages Entirely**

**Good news:** The system can run with **ZERO external packages** using only Python's built-in libraries!

1. **Copy all files to Pythonista** (as described above)
2. **Try running CCF_runner.py directly**
3. **The system will automatically:**
   - Use built-in `urllib` instead of `httpx`/`requests`
   - Use plain text parsing instead of `beautifulsoup4`
   - Skip retry logic (not critical)
   - Handle environment variables manually

**Test if it works:**
- Open `CCF_runner.py` in Pythonista
- Tap the play button ▶️
- If it runs without import errors, you're good!
- If it fails with specific import errors, only install those packages

**Most Pythonista installations have the essential packages built-in.** Try running first!

3. **Verify Installation:**
   - Still in the console, test each package:
   ```python
   import httpx
   print("httpx: OK")
   
   from bs4 import BeautifulSoup
   print("beautifulsoup4: OK")
   
   import tenacity
   print("tenacity: OK")
   ```

**StaTap Method (if available in your Pythonista version):**
- Tap **wrench/gear icon ⚙️** in top-right → Look for "StaTap" in menu
- If found: Tap StaTap → Available tab → Install: `httpx`, `beautifulsoup4`, `tenacity`
- If not found: StaTap is not installed in your Pythonista version

**Note:** `python-dotenv` is not needed - the system now handles environment variables directly on iPad.

### 5. Test the System (MAIN STEP!)

**This is what you should do NOW:**

1. **Copy all files to Pythonista** (steps 1-3 above)
2. **Open `CCF_runner.py`** in Pythonista
3. **Tap the play button ▶️**
4. **Watch the console output:**
   - ✅ **SUCCESS:** Shows "iPad mode" and starts email processing
   - ✅ **You're done!** The system works with built-in libraries
   - ❌ **If it fails:** Note the specific error message

**The system automatically uses:**
- `urllib` for HTTP (built-in)
- Plain text parsing (built-in)  
- Manual env loading (built-in)
- Skips optional features

**Expected successful output:**
```
iPad mode detected
Loading config from env.txt
Starting CCF pipeline
Checking for new trade emails...
```

### 6. Run the App
1. Open `CCF_runner.py` in Pythonista
2. Tap the play button (▶️)
3. The system automatically detects iPad and launches the GUI interface

## How to Use

1. **Launch**: Open Pythonista → Run `CCF_runner.py`
2. **Check Trades**: Tap "🔍 Check for Trades" button
3. **Monitor**: Watch the status and log for results
4. **Repeat**: Check as often as needed throughout the day

## Features

- ✅ **Cross-platform system** - Same code works on Windows and iPad
- ✅ **Automatic platform detection** - No manual configuration needed
- ✅ **Email polling** for CCF signals with deduplication
- ✅ **Trade execution** via Tastytrade API
- ✅ **Real-time status** and logging
- ✅ **Mobile-optimized** touch interface
- ✅ **Staging mode** for safe testing

## Limitations

- ⚠️ **No background execution** - iOS suspends apps when not active
- ⚠️ **Manual triggering** - Must tap button to check for trades
- ⚠️ **Battery dependent** - Keep iPad charged for trading
- ⚠️ **Network required** - Needs internet connection
- ⚠️ **iOS restrictions** - Cannot run continuously in background
- ⚠️ **No file logging** - Due to iPad sandboxing, logs go to console only (no log files saved)

## Tips

- **Keep app active** - Don't switch away or it may suspend
- **Check regularly** - Since no automation, check when you think trades might be available
- **Monitor battery** - Trading requires active internet connection
- **Test first** - Use staging mode (`CCF_PRODUCTION_MODE=False`) to test without real trades
- **Close properly** - Use Pythonista's stop button to exit cleanly

## Troubleshooting

**"Error: [Errno 1] Operation not permitted" when checking for trades:**
- **This is an iPad network restriction!** iPad blocks certain socket operations for security.
- **Solution:** The system automatically skips network tests and tries multiple connection methods.
- **What happens:** The system will show connection attempt logs, then either succeed or show a clear error.
- **If it fails:** Check your `env.txt` file has correct email credentials and you're connected to internet.
- **Expected behavior:** You may see "Skipping network connectivity test on iPad" - this is normal.

**"No StaTap in menu" or "StaTap not found":**
- **This is expected!** StaTap is optional and not in all Pythonista versions
- **Solution:** The system is designed to work WITHOUT StaTap
- Try running `CCF_runner.py` directly - it should work with built-in libraries
- Only install packages if you get specific import errors

**"pip install failed" or "connection error":**
- Ensure you have a stable internet connection
- Try the installation again - sometimes it takes multiple attempts
- If pip fails completely, check your Pythonista version (needs Pythonista 3.3+ for pip)

**"SyntaxError" on pip install commands:**
- **STOP!** Pip may not be available in your Pythonista version
- **BEST SOLUTION:** Try running the system WITHOUT any packages first!
- Go to Method D above - the system can work with zero external packages
- Only install packages if the system specifically fails with import errors

**"pip command not found" in console:**
- Your Pythonista version may not have pip
- Try manual wheel installation instead
- Or update Pythonista to latest version

**Still getting syntax errors:**
- Make sure you're typing exactly: `pip install filename.whl`
- No extra quotes or brackets
- Press Enter after typing the command

**"Cannot find wheel file" after downloading:**
- Files might be in iPad's Downloads folder
- Try: `pip install Downloads/filename.whl`
- Or move the file to Pythonista's directory first
- Check file name matches exactly (case-sensitive)

**"Wheel not supported" error:**
- Make sure you downloaded the correct wheel for your Python version
- `py3-none-any.whl` should work on iPad
- Avoid platform-specific wheels like `macosx` or `linux`

**"pip command not found":**
- Your Pythonista version may be too old
- Update to Pythonista 3.3+ from the App Store
- Check version in Settings → About
- pip is required for package installation

**"No >>> prompt in console":**
- Make sure you're tapping the **console icon** (bottom toolbar), not staying in the script editor
- The console should show `>>>` at the bottom - if not, try tapping the console icon again
- If console shows output from a previous command without `>>>`, tap the **keyboard icon** to bring up the input area
- You can also try pressing Enter a few times to get a fresh prompt
- Restart Pythonista if the console seems stuck

**"ModuleNotFoundError: 'trade_runner'" or other local module errors:**
- The code has been updated to handle import failures gracefully
- **Solution:** Copy the **latest version** of `CCF_runner.py` from your computer to Pythonista
- The new code tries multiple import methods and provides fallback functions
- Make sure all required files are in the same directory: `trade_runner.py`, `email_fetcher.py`, etc.

**"Network errors":**
- Ensure internet connection is stable
- Check email/IMAP credentials in `.env`
- Verify Tastytrade API access
- **On iPad:** Network operations may be restricted - the system handles this automatically

### What to Expect on iPad:

- **Console logs will show:** "Skipping network connectivity test on iPad (sandboxing restrictions)"
- **Then connection attempts:** "Trying IMAP4_SSL_no_cert connection method..."
- **Debug messages in GUI:** The large text area below the button will show detailed debug information
- **Success:** "Connected to mail.hover.com using IMAP4_SSL_no_cert"
- **Or failure:** Clear error messages with connection details

### If Still Getting Errors:

- **Check the GUI log area** - The large text box below the button shows detailed debug information
- **Look for error details** - The exact error location and traceback will be displayed
- **Copy the log content** - Share the text from the GUI log area for troubleshooting
5. **Try staging mode:** Set `CCF_PRODUCTION_MODE=False` in env.txt to test email fetching without API calls (no real trades)

**"Authentication failed":**
- Double-check all credentials in `.env` file
- Ensure Tastytrade tokens are valid and not expired
- For Gmail, use app passwords, not regular passwords

**"Configuration not loaded":**
- Make sure you renamed `.env` to `env.txt` for iPad
- Check that `env.txt` is in the same directory as `CCF_runner.py`
- Verify the file contents are correct

**"No GUI appears":**
- Ensure `ui` module is available (Pythonista-specific)
- Check that you're running `CCF_runner.py`, not another file

## Security Notes

- Credentials are stored locally on iPad in the `.env` file
- Pythonista files are sandboxed by iOS
- Consider using app passwords for email accounts
- Keep iPad secure with passcode/screen lock
- Don't share your Pythonista files with others

## File Structure in Pythonista

After setup, your Pythonista should have:
```
📁 Pythonista Files/
├── CCF_runner.py
├── email_fetcher.py
├── trade_runner.py
├── token_manager.py
├── utils.py
├── occ_symbol_builder.py
├── trade_parser.py
└── env.txt
```

---

**This gives you complete CCF trading control from your iPad with the same reliable system that runs on Windows!** 🎯📱💻