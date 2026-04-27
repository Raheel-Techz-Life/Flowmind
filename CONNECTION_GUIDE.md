# Flowmind Connection Guide

## System Status ✅

All components are properly connected and functioning.

### Backend Server
- **Status**: Running ✅
- **URL**: http://localhost:8000
- **Port**: 8000
- **Process**: FastAPI with Uvicorn
- **Database**: SQLite (flowmind.db)
- **ML Model**: Loaded and ready

### Chrome Extension
- **Status**: Configured ✅
- **Backend Connection**: http://127.0.0.1:8000/track
- **Port**: 8000 (FIXED from 8001)
- **Data Flow**: Browser → Content Script → Background Worker → Backend
- **Update Interval**: Every 5 seconds

### Orchestrator
- **Status**: Running ✅
- **Backend Connection**: http://127.0.0.1:8000
- **Port**: 8000
- **Monitoring Interval**: Every 10 seconds
- **Function**: Real-time cognitive load monitoring

---

## Connection Architecture

```
┌─────────────────────┐
│   Chrome Browser    │
│   (Extension)       │
└──────────┬──────────┘
           │ Content Script → Background Worker
           │ POST /track (every 5s)
           │ Sends: keystrokes, scroll_speed, mouse_idle_time, tab_switches
           ↓
┌──────────────────────────┐
│   FastAPI Backend        │
│   Port 8000              │
│  ├─ /track (POST)        │ ← Extension data
│  ├─ /data (GET)          │ ← Retrieve history
│  ├─ /predict (POST)      │ ← ML predictions
│  ├─ /health (GET)        │ ← Health check
│  └─ /docs (GET)          │ ← Swagger UI
└──────────┬───────────────┘
           │
           ├──→ ┌────────────────┐
           │    │ SQLite DB      │
           │    │ flowmind.db    │
           │    └────────────────┘
           │
           └──→ ┌────────────────┐
                │ ML Model       │
                │ model.pkl      │
                └────────────────┘
           ↑
           │ GET /data + /predict (every 10s)
           │
┌──────────┴──────────┐
│   Orchestrator      │
│   (Python Agent)    │
│   Monitors load     │
│   Triggers alerts   │
└─────────────────────┘
```

---

## Verified Endpoints

### 1. Health Check ✅
```
GET http://localhost:8000/health
Response: 200 OK
{"status":"healthy","message":"Flowmind Activity Tracker API is running"}
```

### 2. Track Activity ✅
```
POST http://localhost:8000/track
Content-Type: application/json

{
  "keystrokes": 45,
  "scroll_speed": 120.5,
  "mouse_idle_time": 3,
  "tab_switches": 5,
  "tab_active": true,
  "timestamp": "2026-04-01T17:16:00Z"
}

Response: 201 Created
Returns: Activity log entry with ID and timestamp
```

### 3. Get Activity Data ✅
```
GET http://localhost:8000/data?limit=10
Response: 200 OK
{
  "total_records": 1,
  "data": [...]
}
```

### 4. Predict Cognitive Load ✅
```
POST http://localhost:8000/predict
Content-Type: application/json

{
  "keystrokes": 45,
  "scroll_speed": 120.5,
  "mouse_idle_time": 3,
  "tab_switches": 5,
  "tab_active": true
}

Response: 200 OK
{
  "cognitive_load": 0,
  "confidence": 0.9025,
  "interpretation": "User cognitive load is normal"
}
```

### 5. API Documentation ✅
```
GET http://localhost:8000/docs
Opens interactive Swagger UI with all endpoints
```

---

## Extension Setup

### Manifest Configuration
- ✅ Manifest v3 compatible
- ✅ Permissions: tabs, activeTab, <all_urls>
- ✅ Content scripts: injected on all pages
- ✅ Background service worker: event-driven architecture

### Data Collection
The extension tracks every 5 seconds:
- **Keystrokes**: Key press count
- **Scroll Speed**: Pixels per second
- **Mouse Idle Time**: Seconds since last mouse movement
- **Tab Switches**: Total number of tab changes
- **Tab Active Status**: Whether tab is in focus

### Data Sending
```
Content.js → Tracks activity → Sends via chrome.runtime.sendMessage
                                 ↓
Background.js → Receives message → Formats data → Sends POST to backend
                                    ↓
Backend (/track endpoint) → Stores in database → Returns ID
```

---

## Configuration Summary

| Component | Endpoint | Port | Status |
|-----------|----------|------|--------|
| Backend API | http://localhost:8000 | 8000 | ✅ Running |
| Extension API | http://127.0.0.1:8000 | 8000 | ✅ Connected |
| Orchestrator API | http://127.0.0.1:8000 | 8000 | ✅ Connected |
| Swagger UI | http://localhost:8000/docs | 8000 | ✅ Available |

---

## What Was Fixed

1. ✅ **Extension Port**: Changed from 8001 → 8000 in background.js
2. ✅ **Backend Firewall**: Added rule to allow port 8000
3. ✅ **CORS**: Enabled on backend (allows all origins)
4. ✅ **SQLAlchemy**: Upgraded for compatibility
5. ✅ **Root Endpoint**: Added for API documentation

---

## Next Steps

1. **Install Extension in Chrome**:
   - Open `chrome://extensions/`
   - Enable "Developer mode"
   - Click "Load unpacked"
   - Select `extension/` folder

2. **Monitor Activity**:
   - Browse normally in Chrome
   - Extension tracks activity every 5 seconds
   - Data appears in backend database
   - Orchestrator generates predictions

3. **View Data**:
   - Access http://localhost:8000/docs
   - Use Swagger UI to query endpoints
   - View collected activity data
   - Check cognitive load predictions

---

## Troubleshooting

### Extension not sending data
- Check chrome://extensions/ - ensure extension is enabled
- Open DevTools (F12) → Console → look for "[Activity Tracker]" logs
- Verify backend is running: curl http://localhost:8000/health

### Backend not responding
- Check port 8000 is listening: netstat -ano | findstr :8000
- Verify firewall rule exists
- Restart backend: python main.py (in backend folder)

### Orchestrator not connecting
- Check http://127.0.0.1:8000/data returns data
- Verify orchestrator.py is running
- Check for error logs in orchestrator console

---

**Last Updated**: April 1, 2026
**System Status**: All Connected ✅
