# Activity Tracker Chrome Extension

A Chrome extension that tracks and logs user activity metrics including keystrokes, scroll speed, mouse idle time, and tab switches.

## Features

- **Keystrokes Tracking**: Counts keystrokes per 5-second interval
- **Scroll Speed**: Measures scrolling velocity in pixels per second
- **Mouse Idle Time**: Tracks how long the mouse hasn't moved (in seconds)
- **Tab Switches**: Counts total tab switches and visibility changes
- **Console Logging**: Automatically logs all metrics every 5 seconds
- **Popup Dashboard**: Quick view of current activity stats
- **Background Tracking**: Service worker logs all tab activity

## Files Included

- **manifest.json** - Extension configuration (Manifest V3)
- **content.js** - Main tracking script that runs on web pages
- **background.js** - Background service worker for extension-level events
- **popup.html** - Popup UI with activity dashboard
- **popup.js** - Popup interaction script
- **README.md** - This file

## Installation

1. Save all files to a folder (e.g., `activity-tracker/`)
2. Open Chrome and go to `chrome://extensions/`
3. Enable "Developer mode" (top right)
4. Click "Load unpacked"
5. Select the folder containing these files
6. The extension will appear in your Chrome toolbar

## Usage

### View Logs in Console

1. Open any website
2. Press `F12` to open Developer Tools
3. Go to the "Console" tab
4. Open web pages and interact normally
5. Watch the console for activity logs every 5 seconds

### Popup Dashboard

1. Click the extension icon in the Chrome toolbar
2. View real-time activity statistics:
   - 📝 Keystrokes (per 5-second period)
   - ⬇️ Scroll Speed (pixels per second)
   - 🖱️ Mouse Idle Time (seconds since last movement)
   - 🔀 Tab Switches (total count)

### Sample Console Output

```
[Activity Tracker] Stats Report
Keystrokes (per 5s): 45
Scroll Speed: 150.25 px/s
Mouse Idle Time: 2s
Tab Switches (total): 3
Timestamp: 2:45:30 PM
Tab Active: YES
```

## How It Works

### Content Script (`content.js`)
- Listens to user interactions on web pages
- Tracks keyboard, mouse, and scroll events
- Detects tab focus/visibility changes
- Logs aggregated stats to browser console every 5 seconds

### Background Service Worker (`background.js`)
- Receives activity updates from content scripts
- Tracks tab-level events and tab switches
- Maintains activity data for all open tabs
- Logs extension-level events

### Popup UI (`popup.html` + `popup.js`)
- Displays current activity metrics
- "Open Console" button shows instructions for viewing logs
- "Reset" button clears stats for the current tab

## Metrics Explanation

| Metric | Description | Unit |
|--------|-------------|------|
| Keystrokes | Number of key presses in the last 5 seconds | count |
| Scroll Speed | Measurement of how fast the page is scrolling | px/s |
| Mouse Idle Time | Duration since the last mouse movement | seconds |
| Tab Switches | Total number of tab focus changes detected | count |

## Permissions

- **tabs**: Access to tab information
- **activeTab**: Access to the currently active tab
- **host_permissions**: Access to all websites for tracking

## Privacy Notice

This extension only logs data to your local browser console. No data is sent to external servers. All tracking is local to your browser and tabs.

## Browser Support

- Google Chrome (Version 88+)
- Chromium-based browsers (Brave, Edge, Opera)

## Notes

- The extension works on all websites except special Chrome pages (chrome://, chrome-extension://)
- Metrics reset every 5 seconds for keystrokes but cumulative for others
- Scroll speed is calculated based on pixel movement per second
- Tab switches include both focus changes and visibility changes
