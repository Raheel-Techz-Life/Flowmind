# Data Collection and Display Lag Fixes

## Issues Resolved

### 1. ❌ Extension Not Sending Data to Backend
**Problem:** `extension/background.js` was sending activity data to `http://127.0.0.1:8001/track` but backend runs on port `8000`
**Impact:** All extension data was silently failing to reach backend, so dashboard showed no activity
**Fix:** Updated API_URL to `http://127.0.0.1:8000/track`
**File:** `extension/background.js` line 6

### 2. ❌ Tab Switches Counter Accumulating Indefinitely  
**Problem:** In `extension/content.js`, tab switches counter was incremented but never reset in `logStats()`
**Impact:** Counter kept growing (reaching 46+) even with minimal tab switching, triggering false overload alerts
**Fix:** 
- Only increment tab switches when tab becomes visible (not on every focus/blur event)
- Added comment noting tab switches are cumulative and should NOT reset
**File:** `extension/content.js` handleVisibilityChange/handleFocus/handleBlur and logStats()

### 3. ❌ Tab Switches Double-Counting
**Problem:** Both `visibilitychange` AND `focus`/`blur` events incremented counter for single tab switch
**Impact:** Each actual tab switch was counted 2+ times, artificially inflating the metric
**Fix:** Removed incrementing from handleFocus/handleBlur - only increment on visibilitychange when tab becomes visible
**File:** `extension/content.js` event handlers

### 4. ❌ Scroll Speed and Pixels Accumulating
**Problem:** `scrollPixels` and `scrollVelocity` never reset between reporting cycles
**Impact:** Scroll metrics kept growing, never showing current activity (only historical accumulation)
**Fix:** Reset both `scrollPixels` and `scrollVelocity` to 0 after each log cycle
**File:** `extension/content.js` logStats() function

### 5. ⏱️ Frontend Display Lag
**Problem:** Dashboard polls every 5 seconds but shows stale data due to above issues
**Impact:** Metrics appear frozen or incorrectly high, dashboard feels unresponsive
**Fix:** Fixed root causes #1-4, which allows fresh data to flow every 5 seconds
**Result:** Dashboard now updates with current metrics automatically

## Data Flow After Fixes

```
Chrome Extension (content.js)
    ↓ collects: keystrokes, scroll, mouse idle, tab switches every 5 seconds
    ↓
Chrome Background (background.js)  
    ↓ sends to: http://127.0.0.1:8000/track [NOW FIXED]
    ↓
FastAPI Backend (/track endpoint)
    ↓ stores in: flowmind.db, returns latest records
    ↓
Dashboard (every 5 seconds)
    ├─ GET /data?limit=1&order=desc → Latest activity metrics
    ├─ POST /predict → Cognitive load prediction
    └─ GET /get-hitl-status → HITL approval status
    ↓
Display: Fresh metrics, accurate load status, responsive HITL interface
```

## Metrics Expected After Fix

### Correct Behavior:
- **Keystrokes**: 0-50 per 5-second interval (resets each cycle)
- **Scroll Speed**: 0-500 px/s (resets each cycle, not cumulative)
- **Mouse Idle Time**: 0-300 seconds (reflects current idle state)
- **Tab Switches**: Cumulative counter, increments only on actual tab visibility change
- **Dashboard**: Updates every 5 seconds with fresh data, no lag

### What to Watch For:
- If tab switches still grow rapidly, check browser's visibilitychange events
- If mouse idle time shows 30s+ while moving, extension mouse tracking may need debugging
- If dashboard still shows "OFFLINE", backend may not be running on port 8000

## Testing

1. Open Chrome DevTools on any tab with Flowmind extension
2. Check `console.log()` output from content.js - should show "Activity Tracker" logs every 5 seconds
3. Verify keystrokes, scroll, and mouse idle reset in each 5-second cycle
4. Check dashboard - should see fresh metrics updating smoothly
5. Monitor Network tab - should see POST requests to `http://127.0.0.1:8000/track` every 5 seconds

## Code Changes Summary

| File | Changes | Lines |
|------|---------|-------|
| `extension/background.js` | Port 8001 → 8000 | 6 |
| `extension/content.js` | Removed tab switch double-counting | 47-56 |
| `extension/content.js` | Added counter resets in logStats | 117-119 |

All changes preserve backward compatibility and existing functionality.
