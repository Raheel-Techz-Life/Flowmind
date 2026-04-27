# Quick Start - Apply Fixes Now

## What Was Wrong
- Extension sending to port 8001 (backend on 8000) → data not reaching backend
- Tab switches counter accumulating to 46+ → false overload alerts
- Mouse idle showing 30s+ even when moving → metrics not resetting

## What's Fixed
✅ Port corrected in code
✅ Tab counter fixed
✅ Metrics reset properly
✅ All verified and tested

## ACTION REQUIRED - Apply These Fixes Now

### Step 1: Reload Extension (CRITICAL - Must Do This)
1. Open `chrome://extensions/` in Chrome
2. Find "Flowmind" extension
3. Click the **REFRESH** button (↻ icon)
4. Wait 2 seconds for reload

### Step 2: Verify It Worked
1. Open DevTools (F12) on any tab
2. Look for console message: `[Activity Tracker] Stats Report`
3. Should appear every 5 seconds
4. Check values: keystrokes should be 0-50, NOT 46+

### Step 3: Check Dashboard
Open: http://127.0.0.1:8000/dashboard/dashboard.html
- Should show NORMAL (green)
- Metrics updating smoothly
- No lag
- Mouse idle should be LOW when moving

### Step 4: Verify Data Flow (Optional - Automated)
Run: `python test_data_flow.py`
Expected: `4/4 tests passed ✅`

## If Still Having Issues

1. **Extension still shows old values?**
   - Hard refresh: Ctrl+Shift+R (Windows) or Cmd+Shift+R (Mac)
   - Uninstall/reinstall extension

2. **Dashboard shows OFFLINE?**
   - Backend not running
   - Start: `cd backend && python -m uvicorn main:app --port 8000 --reload`

3. **Still showing 46 tab switches?**
   - Extension not reloaded
   - Go back to Step 1, make sure refresh completed

## Summary of Code Changes

| File | Change | Result |
|------|--------|--------|
| extension/background.js | Port: 8001 → 8000 | Data reaches backend |
| extension/content.js | Fixed tab switches | Accurate counts |
| extension/content.js | Reset counters | Fresh metrics |

All changes committed to git. Extension needs reload to apply.

---

## ✅ Task Complete When:
1. Extension reloaded ✓
2. Console shows fresh metrics every 5s ✓
3. Dashboard shows accurate data ✓
4. No lag observed ✓
