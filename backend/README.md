# Flowmind Backend - FastAPI Server

A FastAPI backend that receives behavioral data from the Flowmind Chrome extension, stores it in a SQLite database, and provides data retrieval endpoints.

## Overview

The backend provides REST API endpoints for:
- **POST /track** - Receive activity tracking data from Chrome extension
- **POST /predict** - Predict cognitive load using trained ML model
- **GET /data** - Retrieve all stored activity records
- **GET /data/summary** - Get statistics and summaries of activity data
- **DELETE /data** - Clear all activity data
- **GET /health** - Health check endpoint

## Features

- ✅ FastAPI framework for high-performance REST API
- ✅ SQLite database with SQLAlchemy ORM
- ✅ Pydantic models for data validation
- ✅ CORS middleware for Chrome extension communication
- ✅ ML model integration for cognitive load prediction
- ✅ Comprehensive logging
- ✅ Pagination support on data retrieval
- ✅ Summary statistics endpoint
- ✅ Error handling and validation

## Prerequisites

- Python 3.8+
- pip (Python package manager)

## Installation

### 1. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Configure Environment (Optional)

```bash
cp .env.example .env
# Edit .env with your desired configuration
```

### 3. Run the Server

```bash
# Using Python directly
python main.py

# Or using uvicorn directly
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Or using uvicorn without reload (production)
uvicorn main:app --host 0.0.0.0 --port 8000
```

The server will start at `http://localhost:8000`

## API Endpoints

### 1. Health Check
```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "message": "Flowmind Activity Tracker API is running"
}
```

### 2. Track Activity (Chrome Extension)
```http
POST /track
Content-Type: application/json

{
  "keystrokes": 45,
  "scroll_speed": 150.25,
  "mouse_idle_time": 2,
  "tab_switches": 3,
  "tab_active": true,
  "timestamp": "2024-03-26T14:30:00.000Z"
}
```

**Response (201 Created):**
```json
{
  "id": 1,
  "keystrokes": 45,
  "scroll_speed": 150.25,
  "mouse_idle_time": 2,
  "tab_switches": 3,
  "tab_active": true,
  "timestamp": "2024-03-26T14:30:00.000Z",
  "created_at": "2024-03-26T14:30:05.123456"
}
```

### 3. Predict Cognitive Load
```http
POST /predict
Content-Type: application/json

{
  "keystrokes": 45,
  "scroll_speed": 150.25,
  "mouse_idle_time": 2,
  "tab_switches": 3,
  "tab_active": true,
  "timestamp": "2024-03-26T14:30:00.000Z"
}
```

**Response:**
```json
{
  "cognitive_load": 0,
  "confidence": 0.954,
  "interpretation": "User cognitive load is normal"
}
```

**Response (Overloaded):**
```json
{
  "cognitive_load": 1,
  "confidence": 0.652,
  "interpretation": "User appears cognitively overloaded"
}
```

**Description:**
- Uses trained Random Forest ML model to predict cognitive load
- Returns 0 for normal activity, 1 for cognitive overload
- Confidence score indicates prediction certainty
- Model considers behavioral patterns including low keystrokes, high mouse idle time, and frequent tab switches

### 4. Get All Activity Data
```http
GET /data?skip=0&limit=100
```

**Query Parameters:**
- `skip` (optional, default: 0) - Number of records to skip
- `limit` (optional, default: 100) - Maximum records to return (max 1000)

**Response:**
```json
{
  "total_records": 150,
  "data": [
    {
      "id": 1,
      "keystrokes": 45,
      "scroll_speed": 150.25,
      "mouse_idle_time": 2,
      "tab_switches": 3,
      "tab_active": true,
      "timestamp": "2024-03-26T14:30:00.000Z",
      "created_at": "2024-03-26T14:30:05.123456"
    },
    ...
  ]
}
```

### 4. Get Activity Summary
```http
GET /data/summary
```

**Response:**
```json
{
  "total_records": 150,
  "average_keystrokes": 42.5,
  "average_scroll_speed": 145.75,
  "average_idle_time": 3.2,
  "max_keystrokes": 98,
  "total_tab_switches": 47
}
```

### 5. Clear All Data
```http
DELETE /data
```

**Response:**
```json
{
  "deleted_records": 150,
  "message": "All data cleared"
}
```

## Database Schema

### activity_logs Table

```sql
CREATE TABLE activity_logs (
  id INTEGER PRIMARY KEY,
  keystrokes INTEGER DEFAULT 0,
  scroll_speed FLOAT DEFAULT 0.0,
  mouse_idle_time INTEGER DEFAULT 0,
  tab_switches INTEGER DEFAULT 0,
  tab_active BOOLEAN DEFAULT 1,
  timestamp TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

## File Structure

```
backend/
├── main.py              # FastAPI application and endpoints
├── database.py          # SQLAlchemy configuration and models
├── schemas.py           # Pydantic validation models
├── config.py            # Configuration settings
├── requirements.txt     # Python dependencies
├── .env.example        # Environment variables template
└── flowmind.db         # SQLite database (created on first run)
```

## Integration with Chrome Extension

### 1. Update Extension Configuration

Update the Chrome extension to send data to your backend:

```javascript
// In content.js, modify the logStats() method:
chrome.runtime.sendMessage({
  type: 'ACTIVITY_UPDATE',
  data: {
    keystrokesPerSecond,
    scrollSpeed,
    mouseIdleTime,
    tabSwitches,
    timestamp: new Date().toISOString(),
    isTabActive: this.isTabActive
  }
});

// Add to background.js to forward data to backend:
const API_URL = 'http://localhost:8000/track';

chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.type === 'ACTIVITY_UPDATE') {
    fetch(API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        keystrokes: request.data.keystrokesPerSecond,
        scroll_speed: request.data.scrollSpeed,
        mouse_idle_time: request.data.mouseIdleTime,
        tab_switches: request.data.tabSwitches,
        tab_active: request.data.isTabActive,
        timestamp: request.data.timestamp
      })
    }).catch(err => console.log('Backend offline:', err));
  }
});
```

### 2. Update CORS Origins (if needed)

If running the extension from a different origin, update CORS settings in `main.py`:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["chrome-extension://<YOUR_EXTENSION_ID>"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Debugging

### View API Documentation

Once the server is running, open your browser to:
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

### Check Logs

The server logs all activity:
```
INFO: 🚀 Flowmind Activity Tracker API started
INFO: ✅ Activity logged - Keystrokes: 45, Scroll: 150.25px/s
INFO: 📊 Retrieved 35 records (Total: 150)
```

### Database Inspection

```bash
# Using sqlite3 CLI
sqlite3 flowmind.db

# Query activity logs
sqlite> SELECT * FROM activity_logs LIMIT 10;
```

## Performance Tips

1. **Pagination:** Always use `limit` parameter to avoid loading too much data
2. **Cleanup:** Periodically delete old data using `DELETE /data`
3. **Production:** Remove `reload=True` flag for production deployment
4. **Logging:** Adjust `LOG_LEVEL` to reduce log verbosity in production

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "Connection refused" | Ensure FastAPI server is running on correct host/port |
| "CORS error" | Check CORS origins setting in main.py |
| "Database locked" | Close other SQLite connections or restart server |
| "Port 8000 already in use" | Change port: `uvicorn main:app --port 8001` |

## Deployment

### Using Gunicorn + Uvicorn (Production)

```bash
pip install gunicorn
gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app --bind 0.0.0.0:8000
```

### Using Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Notes

- All timestamps are stored in ISO 8601 format
- Database automatically creates tables on first run
- No data is sent externally - everything stays local
- Default SQLite database file: `flowmind.db` in the backend directory

## License

MIT License - Feel free to use for your projects
