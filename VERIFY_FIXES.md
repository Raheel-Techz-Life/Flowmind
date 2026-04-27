# Action Items to Verify Fixes

## ✅ What Was Fixed

The frontend display lag and incorrect metrics were caused by **4 critical bugs** in the data collection system:

1. **Extension sending data to wrong port (8001 vs 8000)** 
   - Fixed in: `extension/background.js` line 6
   - Changed: `http://127.0.0.1:8001/track` → `http://127.0.0.1:8000/track`

2. **Tab switches counter never resetting** 
   - Fixed in: `extension/content.js` logStats() function
   - Added reset: `this.tabSwitchCount` no longer increments on every event

3. **Tab switches double-counting (from focus/blur + visibility events)**
   - Fixed in: `extension/content.js` event handlers
   - Only increments when tab becomes visible now (not hidden)

4. **Scroll velocity & keystroke counts not resetting each cycle**
   - Fixed in: `extension/content.js` logStats() function  
   - Added resets for `scrollVelocity` and `scrollPixels`

## 🔄 To Test the Fixes

### Step 1: Reload the Extension
```
1. Open Chrome DevTools (F12)
2. Go to Extensions tab (chrome://extensions/)
3. Toggle "Flowmind" extension off, then on
   OR click refresh button
```

### Step 2: Verify Data is Flowing
```
1. Open DevTools Console on any page with the extension
2. You should see "[Activity Tracker] Stats Report" every 5 seconds
3. Check that Keystrokes/Scroll/MouseIdle values RESET (go back to 0/low values)
4. Tab Switches should increment SLOWLY (only when actually switching tabs)
```

### Step 3: Check Network Requests  
```
1. Open DevTools Network tab
2. Filter for: track
3. Should see POST requests to http://127.0.0.1:8000/track every 5 seconds
4. Status should be 201 (Created) ✅
5. NOT failing with connection errors ❌
```

### Step 4: Check Dashboard Updates
```
1. Open http://127.0.0.1:8000/dashboard/dashboard.html
2. Should show NORMAL status (green)
3. Metrics should update every 5 seconds
4. Keystrokes should show current activity (not accumulating)
5. Mouse Idle should be low when mouse is active
```

## 🐛 If Still Having Issues

### Mouse Idle Stuck at 30 Seconds
- Check if mousemove events are firing: Open DevTools, type in any field, move mouse
- Look for mousemove events in the console
- If not firing, the extension's mousemove listener may have an issue

### Tab Switches Still High
- Check browser console for duplication
- Verify only one increment per visibility change now
- Could still be legitimate switches from other windows

### Dashboard Still Shows OFFLINE  
- Verify backend is running: `python -m uvicorn main:app --port 8000`
- Check Network tab shows successful requests to port 8000
- Check firewall isn't blocking port 8000

### Still Seeing Lag
- Wait 10-15 seconds for extension to reload and data to flow
- Clear browser cache and reload dashboard
- Restart both extension and backend

## 📊 Expected Metrics After Fix

| Metric | Expected Range | Notes |
|--------|-----------------|-------|
| Keystrokes | 0-50 per 5s | Resets each interval |
| Scroll Speed | 0-500 px/s | Resets each interval |
| Mouse Idle | 0-300s | Current idle duration |
| Tab Switches | Cumulative | Increments only on actual switches |
| Dashboard Refresh | Every 5s | Fresh data, no stale reads |

## 📝 Notes

- The extension now properly sends data to the backend on port 8000
- Counters reset appropriately between 5-second reporting cycles
- Tab switch counting is more accurate (no double-counting)
- Frontend should now display real-time data without lag
- All fixes maintain backward compatibility with existing APIs
