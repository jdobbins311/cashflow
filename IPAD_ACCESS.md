# iPad Access to CCF Runner

Since CCF_runner needs to run on a computer (not directly on iOS), here are the best ways to trigger it from your iPad:

## Option 1: Web Interface (Recommended)

**Start the web trigger:**
```bash
# On your computer
python ccf_trigger.py
# or double-click start_web_trigger.bat
```

**Access from iPad:**
- Open Safari on iPad
- Go to: `http://[your-computer-ip]:8080`
- Click "Run CCF Check" button
- View results and logs in real-time

**Features:**
- ✅ Clean web interface optimized for mobile
- ✅ Real-time status updates
- ✅ View detailed logs
- ✅ Works from any device on your network

## Option 2: Automatic Scheduler

**Run continuously on your computer:**
```bash
python ccf_scheduler.py
```

**Features:**
- ✅ Runs automatically every 30 minutes during market hours
- ✅ No manual intervention needed
- ✅ Logs all activity

## Option 3: Remote Desktop/SSH

Use an iPad SSH client to remotely run CCF_runner:
- Apps: Termius, Blink, a-Shell
- Connect to your computer via SSH
- Run: `python CCF_runner.py`

## Setup Instructions

1. **Find your computer's IP address:**
   - Windows: `ipconfig` in Command Prompt
   - macOS: `ifconfig` in Terminal
   - Look for the local network IP (usually 192.168.x.x or 10.x.x.x)

2. **Make sure both devices are on the same WiFi network**

3. **For web interface:** Start `ccf_trigger.py` on your computer

4. **Access from iPad:** Use the IP address found in step 1

## Security Note

These solutions work on your local network. For remote access outside your home network, you would need to set up port forwarding or a VPN, which adds complexity and security considerations.

## Quick Start

1. On your computer: `python ccf_trigger.py`
2. On iPad: Open Safari → `http://[computer-ip]:8080`
3. Click "Run CCF Check" whenever you want to check for trades!